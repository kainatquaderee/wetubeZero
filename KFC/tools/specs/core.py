"""core/ — URL and video-id helpers."""

from gen import edge, node, page

SRC = "app/src/main/java/dev/wetube/zero/core/Urls.kt"

PAGES = {}

PAGES["core_Urls"] = [
    page(
        "videoIdFromUrl(url: String?): String?",
        meta=f"core/Urls.kt — the only place a video id is extracted from a link",
        h=1700,
        nodes=[
            node("s", "start", "videoIdFromUrl(url)", 40, 40),
            node("d1", "dec", "url.isNullOrBlank() ?", 55, 150),
            node("e1", "end", "Return null", 470, 160),
            node(
                "p2",
                "proc",
                'parsed = runCatching { URL(url) }.getOrNull()\n'
                'host = parsed?.host?.lowercase()?.removePrefix("www.")\n'
                "path = parsed?.path.orEmpty()",
                40,
                340,
                w=340,
                h=80,
            ),
            node("d2", "dec", "parsed == null ||\nhost == null ?", 55, 480, w=260, h=120),
            node("e2", "end", "Return null", 470, 490),
            node("d3", "dec", 'host == "youtu.be" ?', 55, 660),
            node(
                "p3",
                "proc",
                "candidate = path.trim('/').substringBefore('/')",
                490,
                660,
                w=340,
                h=60,
            ),
            node(
                "d4",
                "dec",
                'host.endsWith("youtube.com") ||\nhost.endsWith("youtube-nocookie.com") ?',
                55,
                820,
                w=300,
                h=140,
            ),
            node("e3", "end", "Return null", 490, 840),
            node("d5", "dec", "path prefix ?", 75, 1030),
            node(
                "p4a",
                "proc",
                'candidate = path.removePrefix("/shorts/")\n            .substringBefore(\'/\')',
                490,
                980,
                w=360,
                h=66,
            ),
            node(
                "p4b",
                "proc",
                'candidate = path.removePrefix("/embed/")\n            .substringBefore(\'/\')',
                490,
                1080,
                w=360,
                h=66,
            ),
            node(
                "p4c",
                "proc",
                'candidate = path.removePrefix("/live/")\n            .substringBefore(\'/\')',
                490,
                1180,
                w=360,
                h=66,
            ),
            node(
                "p4d",
                "proc",
                'candidate = queryValue(query, "v")   // /watch?v=…',
                490,
                1280,
                w=360,
                h=60,
            ),
            node("d6", "dec", "isValidVideoId(candidate) ?", 75, 1300, w=250, h=110),
            node("e4", "end", "Return candidate", 490, 1460),
            node("e5", "end", "Return null", 490, 1550),
            node(
                "n1",
                "note",
                "The host test is a real suffix check, so\n"
                "evil-youtu.be.example cannot match.\n"
                "The id is validated because it is later\n"
                'pasted into watch?v= and into the page\n'
                "command bus.",
                900,
                150,
                w=300,
                h=130,
            ),
            node(
                "n2",
                "note",
                "Covers the link shapes the app actually\n"
                "receives: shares and the manifest\n"
                "intent-filter (/watch, /shorts/, /embed/,\n"
                "/live/, youtu.be/<id>).",
                900,
                1030,
                w=300,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p2", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "p3", "YES"),
            edge("d3", "d4", "NO"),
            edge("d4", "e3", "NO"),
            edge("d4", "d5", "YES"),
            edge("d5", "p4a", '"/shorts/"'),
            edge("d5", "p4b", '"/embed/"'),
            edge("d5", "p4c", '"/live/"'),
            edge("d5", "p4d", "else"),
            edge("p3", "d6"),
            edge("p4a", "d6"),
            edge("p4b", "d6"),
            edge("p4c", "d6"),
            edge("p4d", "d6"),
            edge("d6", "e4", "YES"),
            edge("d6", "e5", "NO"),
        ],
    ),
    page(
        "isExternalUrl(url: String): Boolean",
        meta=f"core/Urls.kt — keep http(s) inside the WebView, hand everything else to the OS",
        h=700,
        nodes=[
            node("s", "start", "isExternalUrl(url)", 40, 40),
            node(
                "p1",
                "proc",
                'scheme = url.substringBefore(\':\', "").lowercase()',
                40,
                170,
                w=320,
            ),
            node("d1", "dec", "scheme.isEmpty() ?", 55, 300),
            node("e1", "end", "Return false", 470, 310),
            node(
                "d2",
                "dec",
                "scheme in { http, https, about,\njavascript, data, blob, ws, wss } ?",
                55,
                470,
                w=300,
                h=140,
            ),
            node("e2", "end", "Return false", 470, 460),
            node("e3", "end", "Return true", 470, 580),
            node(
                "n1",
                "note",
                "Everything http(s) stays inside the\n"
                "WebView so the browse session, its\n"
                "cookies and its PO tokens are never\n"
                "handed off to a browser that could\n"
                "not play them anyway.",
                880,
                300,
                w=300,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "e2", "YES"),
            edge("d2", "e3", "NO"),
        ],
    ),
    page(
        "isValidVideoId(id: String?): Boolean",
        meta=f"core/Urls.kt — 11 chars of the URL-safe alphabet",
        h=560,
        nodes=[
            node("s", "start", "isValidVideoId(id)", 40, 40),
            node(
                "d1",
                "dec",
                "id != null &&\nid matches ^[A-Za-z0-9_-]{11}$ ?",
                55,
                160,
                w=300,
                h=140,
            ),
            node("e1", "end", "Return true", 470, 180),
            node("e2", "end", "Return false", 470, 300),
            node(
                "n1",
                "note",
                "Called on every id taken from a URL,\n"
                "a shared payload or the page bridge,\n"
                "so the value can never be a path\n"
                "traversal or a query injection.",
                880,
                160,
                w=300,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "e2", "NO"),
        ],
    ),
]
