"""Relate the actual measuring channel to its calibration records or ordered acquisition events."""

from vector import *
from material import finite

MEDIA = {
    "light": (OCHRE, "8 4"),
    "signal": (BLUE, "4 4"),
    "sample": (JADE, None),
    "mechanical": (MUTE, None),
    "reference": ("#89608a", "10 4"),
}


def build(root, out, p, L):
    s = art(p, 640)
    ds = p["components"]
    objects = {}
    ports = {}
    for spec in ds:
        k = spec["id"]
        vals = L.refs(k, spec["source"], "instrument identity")
        x, y, w, h = spec["rect"]
        if (
            k in objects
            or min(w, h) <= 0
            or x < 30
            or y < 110
            or x + w > 628
            or y + h > 438
        ):
            raise ValueError("Invalid geometry in instrument diagram")
        for fact in vals:
            if isinstance(fact, dict) and any(
                fact[prop] != spec.get(prop)
                for prop in ("id", "label", "ports")
                if prop in fact
            ):
                raise ValueError("Instrument or port differs from source")
        objects[k] = spec
        for key, v in spec["ports"].items():
            side = v["side"]
            t = v.get("fraction", 0.5)
            if not 0 <= t <= 1 or v["medium"] not in MEDIA:
                raise ValueError("Invalid port or medium")
            pos = {
                "left": (x, y + t * h),
                "right": (x + w, y + t * h),
                "top": (x + t * w, y),
                "bottom": (x + t * w, y + h),
            }[side]
            ports[(k, key)] = (pos, v)
    connections = []
    for spec in p["channels"]:
        k = spec["id"]
        a = spec["start"]
        b = spec["end"]
        medium = spec["medium"]
        facts = L.refs(k, spec["source"], "channel endpoints and carrier")
        for v in facts:
            if (
                isinstance(v, dict)
                and {"start", "end", "medium"} <= set(v)
                and [v["start"], v["end"], v["medium"]] != [a, b, medium]
            ):
                raise ValueError("Source topology disagrees with declared channel")
        src, sp = ports[tuple(a)]
        dst, dp = ports[tuple(b)]
        if (
            sp["medium"] != medium
            or dp["medium"] != medium
            or sp.get("direction") == "in"
            or dp.get("direction") == "out"
        ):
            raise ValueError("Source channel is incompatible with a port")
        col, pat = MEDIA[medium]
        g = group(s, k)
        route(
            g, [src, *[tuple(v) for v in spec.get("via", [])], dst], col, "arrow", pat
        )
        connections.append({"id": k, "from": a, "to": b, "medium": medium})
    for k, d in objects.items():
        x, y, w, h = d["rect"]
        g = group(s, k)
        cx = x + w / 2
        cy = y + h / 2
        style = d.get("symbol", "device")
        if style == "vessel":
            points(g, [(x, y), (x, y + h), (x + w, y + h), (x + w, y)], INK, 2.7)
            rect(g, x + 3, y + h * 0.6, w - 6, h * 0.4 - 3, "#accec1")
        else:
            rect(g, x, y, w, h, "#eef4ef", INK, 1.6, 6)
            if style == "light":
                dot(g, cx - 8, cy, 8, "#e7c486", OCHRE)
                route(g, [(cx + 5, cy), (cx + 24, cy)], OCHRE)
            elif style == "filter":
                for j in [-1, 0, 1]:
                    points(
                        g,
                        [(cx + j * 8 - 8, cy + 12), (cx + j * 8 + 8, cy - 12)],
                        JADE,
                        2,
                    )
            elif style == "sensor":
                points(
                    g,
                    [
                        (cx - 16, cy + 9),
                        (cx - 6, cy + 9),
                        (cx - 3, cy - 8),
                        (cx + 3, cy + 6),
                        (cx + 15, cy + 6),
                    ],
                    BLUE,
                    2.3,
                )
            elif style == "display":
                text(
                    g,
                    cx,
                    cy + 6,
                    d.get("display", "U"),
                    19,
                    w - 12,
                    INK,
                    True,
                    "middle",
                    1,
                )
            else:
                text(
                    g, cx, cy + 6, d.get("short", ""), 16, w - 9, INK, True, "middle", 1
                )
        text(g, cx, y + h + 22, d["label"], 16, w + 35, INK, True, "middle", 2)
        for port in d["ports"]:
            pos, details = ports[k, port]
            dot(g, *pos, 3.5, MEDIA[details["medium"]][0])
    meas = []
    panel = p.get("readings")
    if panel:
        if panel["instrument"] not in objects:
            raise ValueError("Unknown instrument for original observations")
        facts = L.refs(
            "measurement-map",
            panel["mapping_source"],
            "instrument-to-record relationship",
        )
        tab = panel["data"]
        for fact in facts:
            if not isinstance(fact, dict):
                continue
            if "instrument" in fact and fact["instrument"] != panel["instrument"]:
                raise ValueError("Readings belong to a different instrument")
            if any(
                fact[key] != tab.get(key)
                for key in ("file", "sheet", "header", "where", "x", "y")
                if key in fact
            ):
                raise ValueError(
                    "Table, channels or record filter differ from original mapping"
                )
            if "port" in fact and (panel["instrument"], fact["port"]) not in ports:
                raise ValueError("Record refers to an absent port")
        for rn, row in L.table(tab):
            if tab.get("where") and any(
                str(row[k]) != str(v) for k, v in tab["where"].items()
            ):
                continue
            key = "reading-" + str(rn)
            xx = finite(L.cell(key, tab, rn, tab["x"]))
            yy = finite(L.cell(key, tab, rn, tab["y"]))
            meas.append((xx, yy, rn))
        if not meas:
            raise ValueError("No source readings for the named instrument")
        xs = [x[0] for x in meas]
        ys = [x[1] for x in meas]
        a, b = min(xs), max(xs)
        c, d = min(ys), max(ys)
        if a == b:
            a -= 0.5
            b += 0.5
        if c == d:
            c -= 0.5
            d += 0.5
        X = lambda v: 713 + (v - a) / (b - a) * 209
        Y = lambda v: 359 - (v - c) / (d - c) * 162
        text(s, 680, 136, panel["title"], 20, 272, INK, True, maxlines=1)
        text(s, 716, 173, panel["y_title"], 15, 220, MUTE, maxlines=1)
        points(s, [(704, 190), (704, 369), (930, 369)], MUTE, 1.4)
        for v in (a, (a + b) / 2, b):
            text(s, X(v), 392, f"{v:g}", 14, 70, MUTE, anchor="middle")
        for v in (c, (c + d) / 2, d):
            text(s, 694, Y(v) + 4, f"{v:g}", 14, 69, MUTE, anchor="end")
            points(s, [(704, Y(v)), (922, Y(v))], GRID, 1)
        if panel.get("connect"):
            points(s, [(X(x), Y(y)) for x, y, r in meas], JADE, 1.9)
        for x, y, r in meas:
            dot(group(s, "reading-" + str(r)), X(x), Y(y), 4.3, JADE, PAPER)
        text(s, 818, 422, panel["x_title"], 16, 236, INK, anchor="middle", maxlines=1)
    steps = p.get("sequence", [])
    if not 1 <= len(steps) <= 5:
        raise ValueError("Supply one to five acquisition events, or split into panels")
    for j, z in enumerate(steps):
        k = "event-" + str(j + 1)
        facts = L.refs(k, z["source"], "acquisition order")
        if any(
            isinstance(f, dict)
            and any(f[q] != z.get(q) for q in ("title", "body") if q in f)
            for f in facts
        ):
            raise ValueError("Acquisition event disagrees with source")
        w = 905 / len(steps)
        x = 47 + w * j
        g = group(s, k)
        points(g, [(x, 483), (x + w - 22, 483)], JADE, 2)
        text(g, x, 510, z["title"], 17, w - 19, INK, True, maxlines=2)
        if z.get("body"):
            text(g, x, 553, z["body"], 15, w - 17, MUTE, maxlines=2)
    footer(s, p, 640)
    store_svg(s, out)
    return {
        "connections": connections,
        "associated_instrument": panel["instrument"] if panel else None,
        "calibration_readings": meas,
        "acquisition_events": [z["title"] for z in steps],
    }
