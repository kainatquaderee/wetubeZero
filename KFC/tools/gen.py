#!/usr/bin/env python3
"""
KFC generator for wetubeZero.

The .kfc format is plain, uncompressed draw.io XML.  Hand-writing it for a
project this size is pure waste, so the diagrams are declared as data in
`specs/*.py` and emitted here with a deterministic layout: no duplicate ids,
no dangling edge endpoints, no overlaps.

Usage:
    python3 KFC/tools/gen.py            # regenerate every diagram + 00_INDEX.kfc
    python3 KFC/tools/gen.py core_Urls  # regenerate just one (no index)
"""

from __future__ import annotations

import glob
import hashlib
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KFC = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

# ---------------------------------------------------------------- shape styles

# kind -> (style, width, height)
KIND = {
    # Start / End: ellipses.
    "start": (
        "ellipse;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontStyle=1",
        170,
        50,
    ),
    "end": (
        "ellipse;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontStyle=1",
        170,
        50,
    ),
    # Process / step: rounded rectangle.
    "proc": (
        "rounded=1;arcSize=15;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
        250,
        66,
    ),
    # Decision: rhombus.  Every outgoing edge must carry a label.
    "dec": (
        "rhombus;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;",
        240,
        116,
    ),
    # Input / output / cross-process hop.
    "io": (
        "shape=parallelogram;perimeter=parallelogramPerimeter;whiteSpace=wrap;html=1;"
        "fillColor=#e1d5e7;strokeColor=#9673a6;",
        250,
        60,
    ),
    # Note / rule: always off the execution chain.
    "note": (
        "shape=note;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#999999;"
        "align=left;spacingLeft=8;",
        320,
        120,
    ),
    # Group / container label.
    "group": (
        "rounded=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"
        "fontStyle=1;align=left;spacingLeft=8",
        260,
        70,
    ),
    # File / artifact box (used by the index).
    "file": (
        "rounded=0;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#999999;"
        "align=left;spacingLeft=6;fontSize=10",
        310,
        34,
    ),
}

EDGE_STYLE = (
    "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;"
    "html=1;endArrow=classic;endFill=1;"
)
DASHED_EDGE_STYLE = EDGE_STYLE.replace("endArrow=classic;", "endArrow=open;dashed=1;")


def esc(text: str) -> str:
    """Attribute-safe text; a literal newline becomes draw.io's <br>."""
    text = text.replace("\n", "&lt;br&gt;")
    return html.escape(text, quote=True)


# ------------------------------------------------------------------- DSL bits


def node(nid, kind, text, x, y, w=None, h=None):
    sw, sh = KIND[kind][1], KIND[kind][2]
    return {
        "id": nid,
        "k": kind,
        "t": text,
        "x": x,
        "y": y,
        "w": w or sw,
        "h": h or sh,
    }


def edge(src, dst, label="", dashed=False):
    return {"s": src, "d": dst, "l": label, "dashed": dashed}


def seq(*ids):
    """Straight chain: seq('a', 'b', 'c') -> a->b->c."""
    return [edge(a, b) for a, b in zip(ids, ids[1:])]


def col(x, y0, step, items):
    """
    Vertical column of nodes.

    items: one of
      (id, kind, text)                     -- default height spacing
      (id, kind, text, dy_gap)             -- explicit extra gap below
    """
    out, y = [], y0
    for it in items:
        nid, kind, text = it[0], it[1], it[2]
        out.append(node(nid, kind, text, x, y))
        gap = it[3] if len(it) > 3 else step
        y += max(gap, KIND[kind][2] + 40)
    return out


def page(name, nodes, edges, meta=None, pid=None, w=1600, h=1200):
    return {
        # A stable digest, not hash(): CPython randomises str hashing per process,
        # so using it here rewrote every diagram id on each run and left the whole
        # tree dirty for no reason.
        "id": pid or ("d" + hashlib.md5(name.encode("utf-8")).hexdigest()[:8]),
        "name": name,
        "nodes": list(nodes),
        "edges": list(edges),
        "meta": meta,
        "w": w,
        "h": h,
    }


# ------------------------------------------------------------------ rendering


def render_page(pg) -> str:
    ids = {n["id"] for n in pg["nodes"]}
    if len(ids) != len(pg["nodes"]):
        dupes = sorted({n["id"] for n in pg["nodes"] if [m["id"] for m in pg["nodes"]].count(n["id"]) > 1})
        raise SystemExit(f"{pg['name']}: duplicate node id(s) {dupes}")
    for e in pg["edges"]:
        for side in ("s", "d"):
            if e[side] not in ids:
                raise SystemExit(f"{pg['name']}: edge endpoint {e[side]!r} is not a node")
        if e["s"] == e["d"]:
            raise SystemExit(f"{pg['name']}: self edge on {e['s']!r}")
    # A decision must label every exit, so no decision may share the rule below.
    for n in pg["nodes"]:
        if n["k"] == "dec":
            outs = [e for e in pg["edges"] if e["s"] == n["id"]]
            if not outs:
                raise SystemExit(f"{pg['name']}: decision {n['id']!r} has no exits")
            for e in outs:
                if not e["l"]:
                    raise SystemExit(f"{pg['name']}: decision {n['id']!r} has an unlabelled exit -> {e['d']}")

    out = []
    out.append(f'  <diagram id="{pg["id"]}" name="{esc(pg["name"])}">')
    out.append(
        f'    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" '
        f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        f'pageWidth="{pg["w"]}" pageHeight="{pg["h"]}" math="0" shadow="0">'
    )
    out.append("      <root>")
    out.append('        <mxCell id="0" />')
    out.append('        <mxCell id="1" parent="0" />')
    for n in pg["nodes"]:
        style = KIND[n["k"]][0]
        out.append(
            f'        <mxCell id="{n["id"]}" value="{esc(n["t"])}" style="{style}" '
            f'vertex="1" parent="1"><mxGeometry x="{n["x"]}" y="{n["y"]}" '
            f'width="{n["w"]}" height="{n["h"]}" as="geometry" /></mxCell>'
        )
    for i, e in enumerate(pg["edges"]):
        style = DASHED_EDGE_STYLE if e["dashed"] else EDGE_STYLE
        if e["l"]:
            style += "labelBackgroundColor=#ffffff;"
        out.append(
            f'        <mxCell id="e{i}" value="{esc(e["l"])}" style="{style}" edge="1" '
            f'parent="1" source="{e["s"]}" target="{e["d"]}">'
            f'<mxGeometry relative="1" as="geometry" /></mxCell>'
        )
    if pg["meta"]:
        out.append(
            f'        <mxCell id="meta" value="{esc(pg["meta"])}" style="text;html=1;'
            f'align=left;verticalAlign=top;whiteSpace=wrap;fontSize=10;fontColor=#666666;" '
            f'vertex="1" parent="1"><mxGeometry x="40" y="-14" width="900" height="40" '
            f'as="geometry" /></mxCell>'
        )
    out.append("      </root>")
    out.append("    </mxGraphModel>")
    out.append("  </diagram>")
    return "\n".join(out)


HEAD = (
    '<mxfile host="app.diagrams.net" agent="wetubezero-kfc" version="24.7.17" type="device">'
)


def render(path, pages):
    ids = [p["id"] for p in pages]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise SystemExit(f"{path}: duplicate diagram id(s) {dupes}")
    body = "\n".join(render_page(p) for p in pages)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(HEAD + "\n" + body + "\n</mxfile>\n")


# --------------------------------------------------------------- 00_INDEX map


def count_shapes(path):
    data = open(path, encoding="utf-8").read()
    return data.count('vertex="1"'), data.count('<diagram id=')


def build_index(targets):
    """Group boxes + one file box per diagram file, using the real shape counts."""
    groups = {}
    for t in targets:
        group = os.path.basename(t).split("_")[0]
        groups.setdefault(group, []).append(t)

    nodes, edges = [], []
    order = sorted(groups.keys(), key=lambda g: TITLE_ORDER.get(g, 99))
    nodes.append(node("root", "group", "wetubeZero — KFC map", 560, 20, w=300, h=60))
    nodes.append(
        node(
            "legend",
            "note",
            "One .kfc per source file, named by path with '/' -> '_'.\n"
            "Every decision labels each exit. Notes stay off the chain.\n"
            "Engine = the system WebView running the real YouTube web app.",
            40,
            20,
            w=420,
            h=110,
        )
    )
    y = 140
    for gi, g in enumerate(order):
        files = sorted(groups[g])
        shapes = 0
        diagrams = 0
        fbs = []
        for f in files:
            s, d = count_shapes(f)
            shapes += s
            diagrams += d
            fbs.append((os.path.basename(f), d, s))
        gy = y
        nodes.append(
            node(
                f"g_{g}",
                "group",
                f"{g}/ — {TITLE[g]}\n{len(files)} files · {diagrams} diagrams · {shapes} shapes",
                40,
                gy,
                w=280,
                h=70,
            )
        )
        for basename, d, s in fbs:
            nodes.append(
                node(
                    f"f_{basename}",
                    "file",
                    f"{basename}\n{d} diagram(s), {s} shapes",
                    380,
                    gy,
                    h=34,
                )
            )
            edges.append(edge(f"g_{g}", f"f_{basename}", "", dashed=True))
            gy += 40
        y = gy + 60
    return page(
        "00 — KFC index (all wetubeZero sources)",
        nodes,
        edges,
        meta="wetubeZero/KFC/00_INDEX.kfc — generated by KFC/tools/gen.py",
        pid="index",
        w=1500,
        h=max(2200, y + 200),
    )


TITLE_ORDER = {
    "core": 0,
    "data": 1,
    "web": 2,
    "assets": 3,
    "net": 4,
    "play": 5,
    "ui": 6,
}
TITLE = {
    "core": "URL and id helpers",
    "data": "settings, stores",
    "web": "WebView engine, bridge, ad blocker",
    "assets": "scripts injected into the page",
    "net": "SponsorBlock, Return YouTube Dislike",
    "play": "background playback, media session",
    "ui": "Compose chrome, watch overlay, screens",
}


# ----------------------------------------------------------------------- main


def main():
    wanted = set(sys.argv[1:])
    os.makedirs(KFC, exist_ok=True)

    written = []
    from specs import ALL_PAGES  # noqa: E402  (kept late so specs can import us)

    for filename, pages in sorted(ALL_PAGES.items()):
        if wanted and filename not in wanted:
            continue
        path = os.path.join(KFC, filename + ".kfc")
        render(path, pages)
        written.append(path)
        print(f"  {filename}.kfc  ({len(pages)} diagram(s))")

    if not wanted:
        targets = glob.glob(os.path.join(KFC, "*.kfc"))
        targets = [t for t in targets if not t.endswith("00_INDEX.kfc")]
        index = os.path.join(KFC, "00_INDEX.kfc")
        render(index, [build_index(sorted(targets))])
        print("  00_INDEX.kfc")

    # Sanity: all emitted files must be well-formed and reference real nodes.
    import xml.etree.ElementTree as ET

    for path in written:
        ET.parse(path)
    print(f"ok — {len(written)} file(s) validated")


if __name__ == "__main__":
    main()
