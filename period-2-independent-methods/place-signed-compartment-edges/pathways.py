"""Draw explicitly signed interactions inside supplied compartments."""

from vectorpage import (
    start,
    finish,
    label,
    lane_heading,
    path,
    box,
    group,
    arrow,
    ellipse,
    TEAL,
    ORANGE,
    BLUE,
    VIOLET,
    MUTE,
    INK,
    GRID,
    PALE,
    PAPER,
)

MARKS = {
    "activation": (TEAL, "arrow"),
    "inhibition": (ORANGE, "bar"),
    "transport": (BLUE, "open"),
    "binding": (VIOLET, "ring"),
    "association": (MUTE, "none"),
    "modification": (VIOLET, "arrow"),
}
SIDES = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}


def target(node, side):
    dx, dy = SIDES[side]
    x, y, w, h = node
    return (x + w / 2 + dx * w / 2, y + h / 2 + dy * h / 2)


def build(p, sources, out):
    d = sources.take("pathway", p["evidence"])
    compartments = {a["id"]: a["label"] for a in d["compartments"]}
    if len(compartments) != len(d["compartments"]) or not 1 <= len(compartments) <= 4:
        raise ValueError("Choose one to four distinct named compartments")
    entries = {v["id"]: v for v in d["nodes"]}
    if len(entries) != len(d["nodes"]) or not entries or len(entries) > 20:
        raise ValueError("Empty or duplicate biological entity")
    rel = {v["id"]: v for v in d["edges"]}
    if len(rel) != len(d["edges"]) or not rel:
        raise ValueError("Supply distinct edge IDs")
    H = 300 + 124 * len(compartments)
    svg = start(p, H)
    bounds = {}
    headings = []
    paths = []
    occupied = set()
    for i, (key, title) in enumerate(compartments.items()):
        y = 127 + 124 * i
        g = group(svg, "zone-" + key)
        box(g, 48, y, 906, 105, PALE[i], GRID, 1.0, 6)
        headings.append((key, y + 22, title))
        for ident, n in entries.items():
            if n["zone"] != key:
                continue
            pos = p.get("positions", {}).get(ident, n.get("slot"))
            if type(pos) is not int or not 0 <= pos < 5 or (pos, key) in occupied:
                raise ValueError("Choose a unique position for each original entity")
            occupied.add((pos, key))
            bounds[ident] = (63 + 177 * pos, y + 37, 144, 46)
    if len(bounds) != len(entries):
        raise ValueError("A biological entity has no original compartment")
    seen = {}
    for key, r in rel.items():
        typ, quality = r["relation"], r["quality"]
        if typ not in MARKS or quality not in ("observed", "interpreted", "proposed"):
            raise ValueError("Unsupported relation or evidence level")
        u, v = r["from"], r["to"]
        if u not in entries or v not in entries or u == v:
            raise ValueError("Resolve relationship endpoint identities")
        z1, z2 = entries[u]["zone"], entries[v]["zone"]
        if typ == "transport" and z1 == z2 and r.get("across_compartment"):
            raise ValueError("Translocation must cross the stated membrane")
        if r.get("source"):
            sources.refs(key, r["source"])
        x = p.get("routes", {}).get(key, {})
        A, B = bounds[u], bounds[v]
        defaults = (
            ("R", "L")
            if A[1] == B[1] and A[0] < B[0]
            else ("L", "R")
            if A[1] == B[1]
            else ("D", "U")
            if A[1] < B[1]
            else ("U", "D")
        )
        sides = x.get("ports", defaults)
        aa, bb = target(A, sides[0]), target(B, sides[1])
        pts = [tuple(q) for q in x.get("via", [])]
        if not pts and A[1] != B[1] and aa[0] != bb[0]:
            hh = (aa[1] + bb[1]) / 2
            pts = [(aa[0], hh), (bb[0], hh)]
        if any(not 54 <= x0 <= 946 or not 114 <= y0 <= H - 155 for x0, y0 in pts):
            raise ValueError("Edge route outside its biological panel")
        col, end = MARKS[typ]
        if quality == "proposed":
            dash = "3 5"
        elif quality == "interpreted":
            dash = "7 4"
        else:
            dash = None
        e = group(svg, "edge-" + key)
        points = [aa, *pts, bb]
        paths.append(points)
        arrow(e, points, col, 2.1, dash, end)
        seen[key] = {
            "from": u,
            "to": v,
            "relation": typ,
            "quality": quality,
            "zones": [z1, z2],
            "end": end,
            "start_xy": aa,
            "end_xy": bb,
        }
    for key, baseline, heading in headings:
        lane_heading(group(svg, "heading-" + key), baseline, heading, paths, size=15)
    for k, n in entries.items():
        if n.get("source"):
            sources.refs(k, n["source"])
        x, y, w, h = bounds[k]
        g = group(svg, "entity-" + k)
        kind = n["class"]
        color = {
            "gene": BLUE,
            "protein": TEAL,
            "receptor": VIOLET,
            "metabolite": ORANGE,
            "process": MUTE,
            "signal": BLUE,
        }.get(kind)
        if color is None:
            raise ValueError("Give the scientific class of each visible entity")
        if kind == "metabolite":
            ellipse(g, x + w / 2, y + h / 2, w / 2, h / 2, PAPER, color)
        else:
            box(g, x, y, w, h, PAPER, color, 1.6, 13 if kind == "process" else 3)
        label(g, x + w / 2, y + 27, n["label"], 15, w - 12, INK, 700, "middle", 1)
    forms = list(dict.fromkeys(x["relation"] for x in seen.values()))
    leg = group(svg, "links-legend")
    for i, typ in enumerate(forms):
        yy = H - 148 + 32 * (i // 3)
        xx = 52 + 301 * (i % 3)
        color, end = MARKS[typ]
        arrow(leg, [(xx, yy), (xx + 35, yy)], color, 2.15, end=end)
        label(leg, xx + 49, yy + 5, p["relation_labels"][typ], 15, 242, MUTE, rows=1)
    qualities = list(dict.fromkeys(x["quality"] for x in seen.values()))
    g = group(svg, "evidence-legend")
    for i, q in enumerate(qualities):
        xx = 51 + 299 * i
        path(
            g,
            [(xx, H - 76), (xx + 34, H - 76)],
            MUTE,
            1.8,
            {"observed": None, "interpreted": "7 4", "proposed": "3 5"}[q],
        )
        label(g, xx + 46, H - 70, p["quality_labels"][q], 15, 241, MUTE, rows=1)
    finish(svg, p, H, out)
    return {
        "entities": {
            k: {
                "zone": v["zone"],
                "class": v["class"],
                "label": v["label"],
                "location": bounds[k],
            }
            for k, v in entries.items()
        },
        "interactions": seen,
        "relation_legend": forms,
        "quality_legend": qualities,
    }
