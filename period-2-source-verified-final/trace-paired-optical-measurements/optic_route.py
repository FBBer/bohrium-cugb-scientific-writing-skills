"""Trace a benign optical protocol's named branches to the original measurement records."""

from collections import defaultdict
from statistics import mean
from source import n, t
from graphic import (
    FG,
    SUB,
    SKY,
    TEAL,
    GRID,
    PALE,
    WHITE,
    arrow,
    block,
    deck,
    end,
    group,
    stroke,
    txt,
)


def port(node, key, direction):
    x, y, w, h = node["box"]
    site, kind = node["ports"][key]
    if kind not in (direction, "both"):
        raise ValueError(
            "An original apparatus port faces the other measurement direction"
        )
    return {
        "left": (x, y + h / 2),
        "right": (x + w, y + h / 2),
        "top": (x + w / 2, y),
        "bottom": (x + w / 2, y + h),
    }[site]


def build(p, src, out):
    form = src.get("instrument-map", p["apparatus"])
    nodes = {r["id"]: {**r, "box": list(map(n, r["box"]))} for r in form["devices"]}
    if len(nodes) != len(form["devices"]) or not 3 <= len(nodes) <= 8:
        raise ValueError("Use only named original instruments for this view")
    for k, v in nodes.items():
        x, y, w, h = v["box"]
        if not 49 <= x < x + w <= 951 or not 147 <= y < y + h <= 466:
            raise ValueError("A named apparatus component exceeds its intended view")
    routes = {r["id"]: r for r in form["routes"]}
    if len(routes) != len(form["routes"]) or len(routes) != 2:
        raise ValueError(
            "Give two distinct paths from the source to separate detector channels"
        )
    if len({z["receiver"] for z in routes.values()}) != 2:
        raise ValueError(
            "Source and reference branches need separately identified detectors"
        )
    drawn = {}
    chain = {}
    for route, r in routes.items():
        v = r["segments"]
        if (
            not v
            or v[0]["from"][0] != form["origin"]
            or v[-1]["to"][0] != r["receiver"]
        ):
            raise ValueError(
                "An optical route misses its original source or stated detector"
            )
        if any(x["to"][0] != y["from"][0] for x, y in zip(v, v[1:])):
            raise ValueError("A route is physically disconnected within the instrument")
        seen = {v[0]["from"][0]}
        for edge in v:
            a, aport = edge["from"]
            b, bport = edge["to"]
            if b in seen:
                raise ValueError("A source path cycles through an earlier component")
            seen.add(b)
            start = port(nodes[a], aport, "out")
            stop = port(nodes[b], bport, "in")
            via = [tuple(map(n, xy)) for xy in edge.get("bend", [])]
            if any(not (49 <= x <= 951 and 147 <= y <= 466) for x, y in via):
                raise ValueError(
                    "An optical path bend leaves the original drawing area"
                )
            ident = (a, aport, b, bport)
            coords = [start, *via, stop]
            if ident in drawn:
                if drawn[ident]["coordinates"] != coords:
                    raise ValueError(
                        "A shared source path has contradictory geometric routes"
                    )
                drawn[ident]["routes"].append(route)
            else:
                drawn[ident] = {"coordinates": coords, "routes": [route]}
        chain[route] = [v[0]["from"][0], *[seg["to"][0] for seg in v]]
    by_channel = defaultdict(list)
    keys = set()
    for i, a in src.rows("detector-reading", p["readouts"], p["fields"]):
        k = (a["set"], a["branch"])
        r = routes[a["branch"]]
        if (
            k in keys
            or a["detector"] != r["receiver"]
            or t(a["unit"]) != t(form["unit"])
        ):
            raise ValueError(
                "A physical reading belongs to a different channel, unit or original sample"
            )
        keys.add(k)
        by_channel[a["branch"]].append(
            {"record": a["set"], "value": n(a["value"]), "row": i}
        )
    if set(by_channel) != set(routes):
        raise ValueError("Keep actual original readbacks for both named detectors")
    root = deck(p, 667)
    block(root, 46, 123, 907, 361, WHITE, GRID, 6)
    palette = dict(zip(routes, (SKY, TEAL)))
    for i, (path, q) in enumerate(drawn.items(), 1):
        cat = q["routes"]
        arrow(
            group(root, f"route-segment-{i}"),
            q["coordinates"],
            SUB if len(cat) > 1 else palette[cat[0]],
            None if len(cat) > 1 or cat[0] == next(iter(routes)) else "6 4",
        )
    for key, v in nodes.items():
        x, y, w, h = v["box"]
        piece = group(root, "apparatus-" + key)
        block(
            piece,
            x,
            y,
            w,
            h,
            PALE[1] if key in {j["receiver"] for j in routes.values()} else PALE[0],
            GRID,
            6,
        )
        txt(
            piece,
            x + w / 2,
            y + h / 2 + 4,
            v["name"],
            w - 12,
            16,
            FG,
            True,
            "middle",
            2,
        )
    result = []
    for i, (route, j) in enumerate(routes.items()):
        color = palette[route]
        z = mean(a["value"] for a in by_channel[route])
        x = 48 + i * 452
        stroke(root, [(x, 521), (x + 34, 521)], color, 2, None if i == 0 else "6 4")
        txt(root, x + 45, 526, j["label"], 402, 16, color, True)
        txt(
            root,
            x + 1,
            553,
            p["mean_text"].format(
                detector=j["receiver"],
                count=len(by_channel[route]),
                value=z,
                unit=form["unit"],
            ),
            433,
            15,
            FG,
            rows=2,
        )
        result.append(
            {
                "route": route,
                "receiver": j["receiver"],
                "original_route": chain[route],
                "raw_readouts": by_channel[route],
                "mean": z,
            }
        )
    warn = src.get("reading-conditions", p["scope"])
    txt(root, 49, 604, warn, 900, 14, SUB, rows=2)
    end(root, out, p, 667)
    return {"branches": result, "unit": form["unit"], "scope": warn}
