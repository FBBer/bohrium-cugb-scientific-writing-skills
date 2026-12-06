"""Verify that paired engineering or research projections identify the same source point."""

from math import dist
from source import n
from graphic import (
    FG,
    SUB,
    TEAL,
    SKY,
    GRID,
    PALE,
    TONES,
    block,
    circle,
    deck,
    end,
    group,
    stroke,
    txt,
)


def build(p, src, out):
    setup = src.get("geometry", p["geometry"])
    size = tuple(map(n, setup["extent"]))
    if len(size) != 3 or min(size) <= 0 or not setup["unit"]:
        raise ValueError(
            "Recorded geometry needs three positive extents and one common length unit"
        )
    readouts = []
    keys = set()
    for i, row in src.rows("position", p["table"], p["fields"]):
        key = row["id"]
        point = tuple(n(row[v]) for v in ("x", "y", "z"))
        if not key or key in keys or any(not 0 <= c <= m for c, m in zip(point, size)):
            raise ValueError(
                "An original point is duplicate or outside the measured geometry"
            )
        readouts.append((key, row["label"], point, i))
        keys.add(key)
    if not 1 <= len(readouts) <= 4:
        raise ValueError(
            "Choose at most four readable original feature locations per plate"
        )
    H = 740
    root = deck(p, H)
    scale = min(616 / size[0], 161 / max(size[1:]))
    left = 80
    x = lambda u: left + u * scale
    views = []
    display = []
    bases = (319, 568)
    for j, (h, title, name) in enumerate(zip((1, 2), p["views"], ("top", "front"))):
        pane = group(root, "projection-" + name)
        y0 = bases[j]
        hi = y0 - size[h] * scale
        txt(pane, 49, y0 - 190, title, 640, 19, FG, True)
        block(pane, left, hi, size[0] * scale, size[h] * scale, PALE[j], SUB, 3)
        for k in (0, 0.25, 0.5, 0.75, 1):
            xx = x(k * size[0])
            stroke(pane, [(xx, hi), (xx, y0)], GRID, 0.9)
            txt(pane, xx, y0 + 19, f"{k * size[0]:g}", 76, 13, SUB, anchor="middle")
        for s in (0, 0.5, 1):
            yy = y0 - size[h] * scale * s
            txt(pane, left - 8, yy + 4, f"{size[h] * s:g}", 45, 13, SUB, anchor="end")
        txt(
            pane,
            left + (size[0] * scale) / 2,
            y0 + 42,
            setup["axes"][0],
            260,
            14,
            SUB,
            anchor="middle",
        )
        txt(pane, left + 2, hi - 9, setup["axes"][h], 270, 14, SUB)
        geometry = {}
        badges = {}
        anchors = [(x(pt[0]), y0 - pt[h] * scale) for _, _, pt, _ in readouts]
        for k, (ident, label, pt, idx) in enumerate(readouts, 1):
            xx, yy = anchors[k - 1]
            obj = group(pane, f"{name}-original-row-{idx}")
            badge = (xx, yy)
            if any(
                dist(badge, value) < 19 for i, value in enumerate(anchors, 1) if i != k
            ):
                moves = (
                    (23, 0),
                    (0, -24),
                    (24, -24),
                    (-24, 0),
                    (0, 24),
                    (-24, 24),
                    (30, 21),
                    (-30, -25),
                )
                choices = [(xx + u, yy + v) for u, v in moves]
                badge = next(
                    (
                        q
                        for q in choices
                        if 54 <= q[0] <= 717
                        and y0 - 178 <= q[1] <= y0 + 8
                        and all(dist(q, other) >= 16 for other in anchors)
                        and all(dist(q, other) >= 19 for other in badges.values())
                    ),
                    None,
                )
                if badge is None:
                    raise ValueError(
                        "Split the crowded coordinate selection across multiple schematic views"
                    )
                stroke(obj, [(xx, yy), badge], TONES[k - 1], 1.15)
                circle(obj, xx, yy, 2.8, TONES[k - 1])
            circle(obj, *badge, 8, TONES[k - 1])
            txt(obj, badge[0], badge[1] + 4, k, 15, 10, WHITE, True, "middle")
            geometry[ident] = [xx, yy]
            badges[ident] = badge
        views.append(geometry)
        display.append(badges)
    txt(root, 753, 136, p["legend"], 197, 18, FG, True)
    for i, (ident, label, pt, idx) in enumerate(readouts, 1):
        y = 172 + (i - 1) * 90
        card = group(root, f"original-position-{idx}")
        circle(card, 762, y, 8, TONES[i - 1])
        txt(card, 762, y + 4, i, 18, 10, WHITE, True, "middle")
        txt(card, 783, y + 4, ident, 169, 15, FG, True)
        txt(card, 751, y + 28, label, 200, 14, FG)
        txt(
            card,
            751,
            y + 49,
            f"({pt[0]:g}, {pt[1]:g}, {pt[2]:g}) {setup['unit']}",
            199,
            13,
            SUB,
        )
    scope = src.get("geometry-scope", p["scope"])
    txt(root, 49, 662, scope, 902, 15, SUB, rows=2)
    end(root, out, p, H)
    return {
        "source_extents": size,
        "unit": setup["unit"],
        "scale_svg_per_unit": scale,
        "features": [
            {
                "id": a,
                "label": b,
                "coordinate": c,
                "source_row": d,
                "top": views[0][a],
                "front": views[1][a],
                "top_label": display[0][a],
                "front_label": display[1][a],
            }
            for a, b, c, d in readouts
        ],
    }


WHITE = "#FFFFFF"
