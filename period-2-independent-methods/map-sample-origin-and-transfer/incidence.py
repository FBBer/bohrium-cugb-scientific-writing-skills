"""Construct a native sectional schematic from typed source records."""

from sourceio import number
from vectorpage import (
    start,
    finish,
    label,
    lane_heading,
    group,
    box,
    ellipse,
    path,
    arrow,
    PALE,
    MUTE,
    INK,
    TEAL,
    BLUE,
    ORANGE,
    PAPER,
    GRID,
)

SYNTAX = {
    "transfers": (TEAL, None, "arrow"),
    "samples": (BLUE, "6 4", "open"),
    "corresponds": (ORANGE, "2 5", "none"),
    "blocks": (ORANGE, None, "bar"),
}


def edge_port(a, aspect):
    x, y, w, h = a
    return {
        "left": (x, y + h / 2),
        "right": (x + w, y + h / 2),
        "top": (x + w / 2, y),
        "bottom": (x + w / 2, y + h),
    }[aspect]


def interior_collision(coords, bounds):
    # Parametric segment clipping against the interior of a device rectangle.
    x, y, w, h = bounds
    small = 0.5
    x, y, w, h = x + small, y + small, w - 2 * small, h - 2 * small
    for (ax, ay), (bx, by) in zip(coords, coords[1:]):
        t0, t1 = 0, 1
        for begin, delta, lo, hi in ((ax, bx - ax, x, x + w), (ay, by - ay, y, y + h)):
            if abs(delta) < 1e-8:
                if not lo <= begin <= hi:
                    break
                continue
            a, b = sorted(((lo - begin) / delta, (hi - begin) / delta))
            t0, t1 = max(t0, a), min(t1, b)
            if t0 > t1:
                break
        else:
            return True
    return False


def unique(values, label_text):
    ids = [v["id"] for v in values]
    if len(set(ids)) != len(ids) or not ids:
        raise ValueError("Ambiguous or absent " + label_text)
    return dict(zip(ids, values))


def build(p, sources, out):
    raw = sources.take("structure", p["model"])
    regions = unique(raw["sections"], "sections")
    points = unique(raw["objects"], "objects")
    links = unique(raw["relations"], "relationships")
    if len(regions) > 3 or len(points) > 15:
        raise ValueError("Split densely populated sections into panels")
    section_rows = {}
    for ident, sec in regions.items():
        items = [x for x in points.values() if x["section"] == ident]
        if not 1 <= len(items) <= 5:
            raise ValueError("Section expected one to five source components")
        section_rows[ident] = items
    if len(points) != sum(map(len, section_rows.values())):
        raise ValueError("A component names a nonexistent section")
    valid = {
        k: v
        for k, v in links.items()
        if v["relation"] in SYNTAX
        and v["from"] in points
        and v["to"] in points
        and v["from"] != v["to"]
    }
    if len(valid) != len(links):
        raise ValueError(
            "Resolve all endpoints and relation types before arranging the sections"
        )
    H = 210 + len(regions) * 154
    root = start(p, H)
    coords = {}
    headings = []
    for i, (key, items) in enumerate(section_rows.items()):
        yy = 120 + 154 * i
        g = group(root, "section-" + key)
        box(g, 49, yy, 903, 126, PALE[i], GRID, 1.1, 8)
        headings.append((key, yy + 27, regions[key]["label"]))
        used = set()
        for k, item in enumerate(items):
            pos = item.get("column", k if len(items) > 1 else 2)
            if type(pos) is not int or not 0 <= pos < 5 or pos in used:
                raise ValueError(
                    "Select a distinct column (0–4) inside each named section"
                )
            used.add(pos)
            coords[item["id"]] = (65 + pos * 172, yy + 49, 143, 56)
            if item.get("source"):
                sources.refs(item["id"], item["source"])
    marks = {}
    for i, (key, raw_link) in enumerate(links.items()):
        typ = raw_link["relation"]
        color, dash, end = SYNTAX[typ]
        a, b = coords[raw_link["from"]], coords[raw_link["to"]]
        pos1, pos2 = raw_link.get(
            "ports",
            ["right", "left"]
            if a[0] < b[0]
            else ["bottom", "top"]
            if a[1] < b[1]
            else ["left", "right"],
        )
        aa, bb = edge_port(a, pos1), edge_port(b, pos2)
        via = [tuple(map(number, xy)) for xy in raw_link.get("via", [])]
        if any(not 50 <= x <= 951 or not 120 <= y <= H - 94 for x, y in via):
            raise ValueError("Link route runs outside the data panel")
        obstacles = {
            k: v
            for k, v in coords.items()
            if k not in (raw_link["from"], raw_link["to"])
        }
        if (
            not via
            and "ports" not in raw_link
            and a[1] == b[1]
            and any(interior_collision([aa, bb], r) for r in obstacles.values())
        ):
            aa, bb = edge_port(a, "top"), edge_port(b, "top")
            via = [(aa[0], aa[1] - 12), (bb[0], bb[1] - 12)]
        elif not via and pos1 in ("bottom", "top") and aa[0] != bb[0]:
            middle = (aa[1] + bb[1]) / 2
            via = [(aa[0], middle), (bb[0], middle)]
        route = [aa, *via, bb]
        crossed = [k for k, r in obstacles.items() if interior_collision(route, r)]
        if crossed:
            raise ValueError("Route crosses unrelated objects: " + ", ".join(crossed))
        g = group(root, "relation-" + key)
        arrow(g, route, color, 2.1, dash, end=end)
        if raw_link.get("source"):
            sources.refs(key, raw_link["source"])
        marks[key] = {
            "from": raw_link["from"],
            "to": raw_link["to"],
            "type": typ,
            "vertices": route,
            "head": end,
            "source_position": p["model"],
        }
        if raw_link.get("label") and raw_link.get("label_xy"):
            x, y = raw_link["label_xy"]
            label(g, x, y, raw_link["label"], 13, 145, color, align="middle", rows=1)
    for key, baseline, heading in headings:
        lane_heading(
            group(root, "heading-" + key),
            baseline,
            heading,
            [x["vertices"] for x in marks.values()],
        )
    for key, item in points.items():
        x, y, w, h = coords[key]
        node = group(root, "object-" + key)
        kind = item.get("kind", "object")
        col = {"sample": BLUE, "control": ORANGE, "object": TEAL}.get(kind, INK)
        box(node, x, y, w, h, PAPER, col, 1.5, 7)
        if kind == "sample":
            ellipse(node, x + 11, y + 13, 3.2, 3.2, col)
        elif kind == "control":
            path(node, [(x + 10, y + 18), (x + 10, y + 8), (x + 20, y + 8)], col, 1.7)
        label(
            node,
            x + w / 2,
            y + 32,
            item["label"],
            16,
            w - 12,
            INK,
            700,
            "middle",
            rows=2,
        )
    key = g = group(root, "legend")
    for j, typ in enumerate(dict.fromkeys(x["relation"] for x in links.values())):
        col, dash, end = SYNTAX[typ]
        xx = 50 + 228 * j
        leg = p["legend"][typ]
        arrow(g, [(xx, H - 75), (xx + 36, H - 75)], col, 2.2, dash, end)
        label(g, xx + 49, H - 70, leg, 15, 169, MUTE, rows=1)
    finish(root, p, H, out)
    return {
        "sections": {
            key: [node["id"] for node in pos] for key, pos in section_rows.items()
        },
        "objects": coords,
        "relations": marks,
    }
