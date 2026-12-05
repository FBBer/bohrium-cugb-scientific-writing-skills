"""Trace the carriers and connection ports of an experimental setup."""

from vectorpage import (
    start,
    finish,
    arrow,
    box,
    path,
    label,
    ellipse,
    group,
    TEAL,
    BLUE,
    ORANGE,
    VIOLET,
    PAPER,
    GRID,
    INK,
    MUTE,
    PALE,
)
from sourceio import number

TYPES = {
    "flow": (TEAL, None, "arrow"),
    "signal": (BLUE, "4 5", "arrow"),
    "feedback": (VIOLET, "7 4", "open"),
    "optical": (ORANGE, "8 4", "arrow"),
    "manual": (ORANGE, "2 5", "open"),
}


def build(p, sources, out):
    record = sources.take("original-setup", p["apparatus"])
    instruments = record["devices"]
    devices = {d["id"]: d for d in instruments}
    if not devices or len(devices) != len(instruments):
        raise ValueError("Require distinct apparatus devices")
    positions = p["positions"]
    if set(positions) != set(devices):
        raise ValueError("Every original device must have a visible position")
    boxes = {}
    ports = {}
    for k, d in devices.items():
        x, y, w, h = map(number, positions[k])
        if not (
            53 <= x < x + w <= 947 and 135 <= y < y + h <= 455 and w >= 76 and h >= 41
        ):
            raise ValueError("A device falls outside the apparatus panel")
        boxes[k] = (x, y, w, h)
        for pin, spec in d["ports"].items():
            if spec["medium"] not in TYPES or spec["direction"] not in (
                "in",
                "out",
                "both",
            ):
                raise ValueError("Unknown original port direction or carrier")
            side = spec["side"]
            z = number(spec.get("fraction", 0.5))
            if not 0 <= z <= 1:
                raise ValueError("The port lies outside its original device")
            coords = {
                "left": (x, y + h * z),
                "right": (x + w, y + h * z),
                "top": (x + w * z, y),
                "bottom": (x + w * z, y + h),
            }
            ports[k, pin] = (spec, coords[side])
    v = sorted(boxes.items())
    for i, (k, (x, y, w, h)) in enumerate(v):
        for z, (a, b, c, d) in v[:i]:
            if max(a, x) < min(a + c, x + w) and max(b, y) < min(b + d, y + h):
                raise ValueError(f"Device boxes intersect: {k} and {z}")
    H = 652
    root = start(p, H)
    if p.get("areas"):
        for i, area in enumerate(p["areas"]):
            x, y, w, h = area["rect"]
            g = group(root, "area-" + str(i + 1))
            box(g, x, y, w, h, PALE[i % len(PALE)], GRID, 0.85, 7)
            label(g, x + 15, y + 22, area["label"], 15, w - 29, MUTE, 700, rows=1)
    observed = {}
    for rel in record["links"]:
        key = rel["id"]
        m = rel["medium"]
        if key in observed:
            raise ValueError("Duplicate apparatus channel")
        u, v = tuple(rel["from"]), tuple(rel["to"])
        s, A = ports[u]
        d, B = ports[v]
        if (
            s["medium"] != m
            or d["medium"] != m
            or s["direction"] == "in"
            or d["direction"] == "out"
        ):
            raise ValueError(
                "Carrier, port and orientation must agree with the original apparatus"
            )
        route = [tuple(map(number, q)) for q in p.get("routes", {}).get(key, [])]
        if any(not 54 <= x <= 946 or not 126 <= y <= 503 for x, y in route):
            raise ValueError("Link path leaves the drawing area")
        c, pat, head = TYPES[m]
        g = group(root, "link-" + key)
        arrow(g, [A, *route, B], c, 2.25, pat, head)
        if rel.get("source"):
            sources.refs("link-" + key, rel["source"])
        if key in p.get("link_label_positions", {}):
            xx, yy = p["link_label_positions"][key]
            label(g, xx, yy, rel["label"], 14, 164, c, align="middle", rows=1)
        observed[key] = {
            "from": rel["from"],
            "to": rel["to"],
            "medium": m,
            "vertices": [A, *route, B],
        }
    for k, d in devices.items():
        x, y, w, h = boxes[k]
        g = group(root, "device-" + k)
        col = TEAL
        if d.get("form") == "reservoir":
            path(g, [(x, y), (x, y + h), (x + w, y + h), (x + w, y)], INK, 2.2)
            box(g, x + 2, y + h * 0.65, w - 4, h * 0.35 - 2, "#BADBCB")
        else:
            box(g, x, y, w, h, PAPER, INK, 1.45, 7 if d.get("form") == "sensor" else 3)
        label(
            g, x + w / 2, y + h / 2 + 4, d["label"], 16, w - 10, INK, 700, "middle", 2
        )
        for pin in d["ports"]:
            spec, (px, py) = ports[k, pin]
            ellipse(g, px, py, 3.4, 3.4, TYPES[spec["medium"]][0], PAPER, 0.65)
        if d.get("source"):
            sources.refs("device-" + k, d["source"])
    lo = group(root, "carrier-key")
    for i, k in enumerate(dict.fromkeys(v["medium"] for v in observed.values())):
        xx = 51 + 301 * (i % 3)
        yy = 535 + 31 * (i // 3)
        color, dash, head = TYPES[k]
        arrow(lo, [(xx, yy), (xx + 38, yy)], color, 2.1, dash, head)
        label(lo, xx + 51, yy + 5, p["medium_legend"][k], 15, 238, MUTE, rows=1)
    finish(root, p, H, out)
    return {
        "channels": observed,
        "ports": [
            {
                "device": k,
                "port": pin,
                "medium": s["medium"],
                "direction": s["direction"],
                "point": v,
            }
            for (k, pin), (s, v) in ports.items()
        ],
    }
