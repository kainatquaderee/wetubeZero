"""net/ — SponsorBlock, Return YouTube Dislike and stream resolving."""

from gen import edge, node, page

PAGES = {}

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

# --------------------------------------------------------- the download sink

PAGES["net_StreamSaver"] = [
    page(
        "StreamSaver.fetch(client, track, target, …) — write one file",
        meta="net/StreamSaver.kt — the addresses come from StreamResolver, and a download is a copy",
        h=700,
        nodes=[
            node(
                "s",
                "start",
                "fetch(client, track, target, limitBytes, renew, onProgress)",
                40,
                40,
                w=520,
            ),
            node("p1", "proc", "withContext(Dispatchers.IO)", 40, 150, w=320),
            node(
                "p2",
                "io",
                "BufferedOutputStream(target, 256 KiB)",
                40,
                250,
                w=400,
                h=60,
            ),
            node(
                "p3",
                "proc",
                "pull(client, track, out, limitBytes, renew, onProgress)",
                40,
                360,
                w=520,
                h=70,
            ),
            node("e1", "end", "return have — the bytes written", 40, 500, w=340),
            node(
                "n1",
                "note",
                "Cancelling the caller's job closes the socket\n"
                "underneath the transfer and cancels the OkHttp\n"
                "call (Job.invokeOnCompletion). Whatever was\n"
                "written stays on disk, for the caller to keep or\n"
                "delete — never silently shortened.",
                640,
                150,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e1"),
        ],
    ),
    page(
        "StreamSaver.pull(…) — the ask, and the refusal ladder",
        meta="net/StreamSaver.kt — wide open first; narrow the ask before replacing the address",
        h=2200,
        nodes=[
            node(
                "s",
                "start",
                "pull(client, first, out, limitBytes, renew, onProgress)",
                40,
                40,
                w=500,
            ),
            node(
                "p1",
                "proc",
                "have = 0 · total = -1\n"
                "span = CHUNK (8 MiB) · open = true\n"
                "mints = 0 · dry = 0",
                40,
                150,
                w=400,
                h=100,
            ),
            node("d0", "dec", "total < 0  ||  have < total ?", 55, 300, w=340, h=120),
            node(
                "e1",
                "end",
                "return have — over mints+1 address(es)",
                520,
                320,
                w=340,
            ),
            node(
                "p2",
                "proc",
                "range = open\n"
                "  ? \"bytes=$have-\"\n"
                "  : \"bytes=$have-(have+span-1)\"",
                40,
                470,
                w=420,
                h=100,
            ),
            node(
                "p3",
                "io",
                "GET track.url   User-Agent · Referer · Range",
                40,
                620,
                w=420,
                h=70,
            ),
            node("d1", "dec", "code in 200..299 ?", 55, 740, w=320, h=120),
            node(
                "p4",
                "proc",
                "total = totalOf(Content-Range) ?: total",
                40,
                910,
                w=420,
                h=60,
            ),
            node(
                "p5",
                "proc",
                "drop(body, out, have, limitBytes, total)",
                40,
                1010,
                w=440,
                h=60,
            ),
            node(
                "d2",
                "dec",
                "IOException and nothing new landed ?",
                55,
                1120,
                w=380,
                h=120,
            ),
            node("e2", "end", "throw io", 520, 1140, w=180),
            node("d3", "dec", "have > before ?", 55, 1300, w=300, h=110),
            node("e3", "end", "error — the file stopped arriving", 520, 1290, w=340),
            node("p6", "proc", "have = landed  ·  dry = 0", 40, 1460, w=360, h=60),
            node(
                "n1",
                "note",
                "Wide open first: one request for the whole\n"
                "file when the address allows it. A 403/416 is\n"
                "about the shape of the ask or about the\n"
                "address itself, so the ask narrows before the\n"
                "address is replaced. Every byte already\n"
                "written is kept; nothing is fetched twice.",
                840,
                300,
                w=420,
                h=170,
            ),
            node(
                "n2",
                "note",
                "Measured on the test device: YouTube serves\n"
                "the first ~60 s of some 1080p pictures and\n"
                "then refuses every byte after that, from every\n"
                "address, at every range size. The bytes that\n"
                "did arrive are real, but a piece of a file is\n"
                "not shipped as the whole thing.",
                40,
                1600,
                w=440,
                h=180,
            ),
            node(
                "d4",
                "dec",
                "code == 403 || code == 416 ?",
                840,
                740,
                w=360,
                h=120,
            ),
            node(
                "e4",
                "end",
                "error — YouTube refused the file (code)",
                1260,
                755,
                w=320,
            ),
            node("d5", "dec", "open ?", 855, 910, w=280, h=110),
            node(
                "p7",
                "proc",
                "open = false   // ask a closed range",
                840,
                1070,
                w=400,
                h=60,
            ),
            node(
                "d6",
                "dec",
                "span > MIN_SPAN (256 KiB) ?",
                855,
                1180,
                w=340,
                h=120,
            ),
            node(
                "p8",
                "proc",
                "span = (span / 4) ≥ MIN_SPAN",
                840,
                1350,
                w=380,
                h=60,
            ),
            node(
                "d7",
                "dec",
                "mints ≥ 12  ||  dry ≥ 2 ?",
                855,
                1460,
                w=340,
                h=120,
            ),
            node("e5", "end", "throw Truncated(have, total)", 1260, 1475, w=320),
            node("d8", "dec", "renew == null ?", 855, 1630, w=300, h=110),
            node(
                "e6",
                "end",
                "have > 0 ? Truncated(have, total)\n: error — YouTube refused the file",
                1260,
                1645,
                w=340,
            ),
            node(
                "d9",
                "dec",
                "fresh.mime == first.mime ?",
                855,
                1790,
                w=360,
                h=120,
            ),
            node(
                "e7",
                "end",
                "error — a different stream for the rest",
                1260,
                1805,
                w=320,
            ),
            node(
                "p9",
                "proc",
                "mints++ · dry++ · track = fresh\nspan = CHUNK · open = true",
                840,
                1960,
                w=400,
                h=100,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d0"),
            edge("d0", "e1", "NO"),
            edge("d0", "p2", "YES"),
            edge("p2", "p3"),
            edge("p3", "d1"),
            edge("d1", "d4", "NO"),
            edge("d1", "p4", "YES"),
            edge("p4", "p5"),
            edge("p5", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "e3", "NO"),
            edge("d3", "p6", "YES"),
            edge("p6", "d0"),
            edge("d4", "e4", "NO"),
            edge("d4", "d5", "YES"),
            edge("d5", "p7", "YES"),
            edge("d5", "d6", "NO"),
            edge("p7", "d0"),
            edge("d6", "p8", "YES"),
            edge("d6", "d7", "NO"),
            edge("p8", "d0"),
            edge("d7", "e5", "YES"),
            edge("d7", "d8", "NO"),
            edge("d8", "e6", "YES"),
            edge("d8", "d9", "NO"),
            edge("d9", "e7", "NO"),
            edge("d9", "p9", "YES"),
            edge("p9", "d0"),
        ],
    ),
    page(
        "StreamSaver.drop(body, out, start, …) — copy one answer",
        meta="net/StreamSaver.kt — bytes are counted as they land, so a broken answer keeps its part",
        h=1150,
        nodes=[
            node(
                "s",
                "start",
                "drop(body, out, start, limitBytes, total, onProgress)",
                40,
                40,
                w=540,
            ),
            node(
                "p1",
                "proc",
                "written = start\nbuffer = ByteArray(256 KiB)",
                40,
                150,
                w=360,
                h=80,
            ),
            node(
                "p4",
                "proc",
                "coroutineContext.ensureActive()   // cancel point",
                40,
                260,
                w=440,
                h=60,
            ),
            node(
                "d0",
                "dec",
                "read = input.read(buffer)  >= 0 ?",
                55,
                360,
                w=380,
                h=120,
            ),
            node("e0", "end", "return written", 520, 375, w=220),
            node("d3", "dec", "read == 0 ?", 55, 530, w=280, h=110),
            node(
                "p2",
                "proc",
                "out.write(buffer, 0, read)\nwritten += read",
                40,
                690,
                w=360,
                h=80,
            ),
            node(
                "d1",
                "dec",
                "limitBytes > 0  &&  written > limitBytes ?",
                55,
                820,
                w=420,
                h=120,
            ),
            node("e1", "end", "error — download limit reached", 520, 835, w=340),
            node("p3", "proc", "onProgress(written, total)", 40, 990, w=300, h=60),
            node(
                "n1",
                "note",
                "The count is kept as the bytes land, not when the\n"
                "answer ends: a connection that dies halfway leaves\n"
                "what it delivered on disk, and pull() continues\n"
                "from that number rather than losing it.",
                620,
                150,
                w=430,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p4"),
            edge("p4", "d0"),
            edge("d0", "e0", "NO"),
            edge("d0", "d3", "YES"),
            edge("d3", "p4", "YES"),
            edge("d3", "p2", "NO"),
            edge("p2", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p3", "NO"),
            edge("p3", "p4"),
        ],
    ),
    page(
        "StreamSaver.join(picture, sound, target) — one MP4",
        meta="net/StreamSaver.kt — copies samples, never re-encodes",
        h=1300,
        nodes=[
            node("s", "start", "join(picture, sound, target, onProgress)", 40, 40, w=460),
            node(
                "p1",
                "proc",
                "video = MediaExtractor() · audio = MediaExtractor()\n"
                "muxer = MediaMuxer(target, MUXER_OUTPUT_MPEG_4)",
                40,
                150,
                w=480,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "video.setDataSource(picture) · audio.setDataSource(sound)",
                40,
                280,
                w=520,
                h=60,
            ),
            node(
                "p3",
                "proc",
                "videoTrack = trackOf(video, \"video/\")\n"
                "audioTrack = trackOf(audio, \"audio/\")",
                40,
                380,
                w=440,
                h=80,
            ),
            node(
                "d0",
                "dec",
                "videoTrack < 0 || audioTrack < 0 ?",
                55,
                510,
                w=380,
                h=120,
            ),
            node(
                "e0",
                "end",
                "error — no picture and a sound",
                520,
                525,
                w=340,
            ),
            node(
                "p4",
                "proc",
                "select both · addTrack both · muxer.start()",
                40,
                680,
                w=460,
                h=60,
            ),
            node(
                "p5",
                "proc",
                "copy(video, videoOut, muxer, onProgress)\n"
                "copy(audio, audioOut, muxer, onProgress)",
                40,
                780,
                w=520,
                h=80,
            ),
            node("p6", "proc", "muxer.stop()", 40, 910, w=200, h=60),
            node("e1", "end", "the MP4 is written", 40, 1020, w=260),
            node(
                "g1",
                "group",
                "trackOf(source, prefix) — first track whose MIME starts with prefix\n"
                "copy(source, outTrack, muxer) — every sample, 2 MiB buffer,\n"
                "progress every 64 samples",
                620,
                150,
                w=460,
                h=90,
            ),
            node(
                "n1",
                "note",
                "Samples are copied with their own timestamps and\n"
                "codec configs — no re-encode, so the result is the\n"
                "original quality at a fraction of the time. It fails\n"
                "loudly rather than writing a broken file; the caller\n"
                "then has a muxed fallback.\n\n"
                "finally: muxer, video and audio are released even\n"
                "when the join throws.",
                620,
                380,
                w=440,
                h=180,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d0"),
            edge("d0", "e0", "YES"),
            edge("d0", "p4", "NO"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e1"),
        ],
    ),
]
