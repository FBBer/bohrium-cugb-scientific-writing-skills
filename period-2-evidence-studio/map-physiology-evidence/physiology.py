"""Map evidence for biological relations to state-aware, editable vector objects."""

from drawing import *

SIGNS = {
    "promotes": "arrow",
    "inhibits": "bar",
    "moves": "arrow",
    "associated": "none",
    "observed-next": "arrow",
    "binds": "none",
}
COL = {
    "promotes": TEAL,
    "inhibits": ORANGE,
    "moves": BLUE,
    "associated": MUTE,
    "observed-next": BLUE,
    "binds": TEAL,
}


def build(root, out, p, ev):
    nodes = p["nodes"]
    links = p["relations"]
    ids = [n["id"] for n in nodes]
    if len(set(ids)) != len(ids):
        raise ValueError("An entity ID must be unique")
    H = int(p.get("height", 645))
    svg = frame(p["title"], p.get("subtitle", ""), H)
    seen = {}
    log = []
    for region in p.get("regions", []):
        r = el(svg, "g", id=region["id"])
        x, y, w, h = region["rect"]
        bindrefs(
            ev, region["id"], region["source"], "compartment or experimental state"
        )
        box(r, x, y, w, h, region.get("fill", "#f3f7f4"), "#c8d8d0", 1.2, 12)
        text(r, x + 13, y + 24, region["label"], 17, MUTE, True)
    for n in nodes:
        x, y, w, h = n["rect"]
        if min(w, h) < 12 or min(x, y) < 0 or x + w > 998 or y + h > H - 40:
            raise ValueError("Entity exceeds drawing area")
        bindrefs(ev, n["id"], n["source"], "biological entity or observed state")
        seen[n["id"]] = (x, y, w, h)

    def dock(id, side):
        x, y, w, h = seen[id]
        return {
            "W": (x, y + h / 2),
            "E": (x + w, y + h / 2),
            "N": (x + w / 2, y),
            "S": (x + w / 2, y + h),
        }[side]

    for i, r in enumerate(links):
        a, b = r["from"], r["to"]
        kind = r["kind"]
        ident = r.get("id", "relation-" + str(i))
        refs = r["source"]
        if a not in seen or b not in seen or kind not in SIGNS:
            raise ValueError("Unrecognized biological entity or relation")
        if r.get("certainty", "observed") not in ("observed", "supported", "proposed"):
            raise ValueError("Declare evidence strength")
        bindrefs(ev, ident, refs, "evidence for " + kind)

        def quotes(q):
            return [
                (
                    d.get("file"),
                    d.get("pointer", d.get("page", d.get("line"))),
                    norm(d["quote"]),
                )
                for d in ([q] if isinstance(q, dict) else q)
                if d.get("quote")
            ]

        edge_quotes = quotes(refs)
        if (
            kind == "associated"
            and r.get("certainty", "observed") == "observed"
            and edge_quotes
        ):
            for ent in (a, b):
                qs = quotes(next(n["source"] for n in nodes if n["id"] == ent))
                if (
                    qs
                    and any(x[:2] == y[:2] for x in qs for y in edge_quotes)
                    and not any(
                        x[:2] == y[:2] and x[2] in y[2] for x in qs for y in edge_quotes
                    )
                ):
                    raise ValueError(
                        "The observed association needs original support for both endpoint phenotypes"
                    )
        g = el(svg, "g", id=ident)
        s, e = r.get("sides", ["E", "W"])
        u = dock(a, s)
        v = dock(b, e)
        via = r.get("via", [])
        pts = [u, *[tuple(pt) for pt in via], v]
        if not via and u[0] != v[0] and u[1] != v[1]:
            if s in ("E", "W"):
                mx = (u[0] + v[0]) / 2
                pts = [u, (mx, u[1]), (mx, v[1]), v]
            else:
                my = (u[1] + v[1]) / 2
                pts = [u, (u[0], my), (v[0], my), v]
        dash = (
            "7 5" if r.get("certainty") == "proposed" or kind == "associated" else None
        )
        arrow(g, pts, COL[kind], SIGNS[kind], dash)
        if r.get("label"):
            xy = r.get("label_at", [(u[0] + v[0]) / 2, (u[1] + v[1]) / 2 - 12])
            text(g, *xy, r["label"], 16, COL[kind], anchor="middle")
        log.append(
            {
                "id": ident,
                "subject": a,
                "predicate": kind,
                "object": b,
                "end_mark": SIGNS[kind],
                "certainty": r.get("certainty", "observed"),
                "condition": r.get("condition"),
                "source": refs,
            }
        )
    for n in nodes:
        x, y, w, h = seen[n["id"]]
        g = el(svg, "g", id=n["id"])
        style = n.get("glyph", "entity")
        color = n.get("color", TEAL)
        if style == "pore":
            mid = x + w / 2
            cy = y + h * 0.33
            for direction in (-1, 1):
                d = direction
                el(
                    g,
                    "path",
                    d=f"M {mid + d * 4} {cy - 18} C {mid + d * 41} {cy - 35}, {mid + d * 45} {cy + 28}, {mid + d * 4} {cy + 22} Q {mid + d * 23} {cy} {mid + d * 4} {cy - 18} Z",
                    fill="#abd19e",
                    stroke=TEAL,
                    stroke_width=1.8,
                )
            text(g, mid, y + h - 7, n["label"], 18, INK, True, "middle", w)
        elif style == "light":
            cx = x + w / 2
            cy = y + 18
            circ(g, cx, cy, 9, ORANGE)
            for j in range(8):
                angle = j * math.pi / 4
                path(
                    g,
                    [
                        (cx + 13 * math.cos(angle), cy + 13 * math.sin(angle)),
                        (cx + 20 * math.cos(angle), cy + 20 * math.sin(angle)),
                    ],
                    ORANGE,
                    2,
                )
            text(g, cx, y + h - 8, n["label"], 18, INK, True, "middle", w)
        else:
            fill = n.get("fill", "#e3eeeb" if style == "entity" else "#f5eadd")
            box(g, x, y, w, h, fill, color, 1.5, 20 if style == "entity" else 5)
            rr = lines(n["label"], 19, w - 16)
            first = y + h / 2 - (len(rr) - 1) * 12 + 6
            text(g, x + w / 2, first, "\n".join(rr), 19, INK, True, "middle")
    if p.get("limit"):
        z = p["limit"]
        bindrefs(ev, "boundary", z["source"], "scope")
        text(svg, 46, H - 67, z["text"], 18, MUTE, maxw=905, id="boundary")
    foot(svg, p.get("caption", ""), H)
    save(svg, out)
    return {"relations": log, "nodes": ids, "coordinates": seen}
