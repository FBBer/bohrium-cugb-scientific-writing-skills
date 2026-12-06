"""Connect apparatus port identities to source-calibration observations."""

from drawing import *
from originals import numeric, text

TYPES = {
    "fluid": (JADE, None),
    "voltage": (BLUE, "4 4"),
    "optical": (EARTH, "7 4"),
    "manual": (PURPLE, "2 4"),
}


def port(box, kind):
    x, y, w, h = box
    f = numeric(kind.get("fraction", 0.5))
    if not 0 <= f <= 1:
        raise ValueError("A connector cannot be outside the device")
    return {
        "right": (x + w, y + f * h),
        "left": (x, y + f * h),
        "top": (x + f * w, y),
        "bottom": (x + f * w, y + h),
    }[kind["side"]]


def build(p, src, out):
    definition = src.at("original-apparatus", p["definition"])
    nodes = {d["id"]: d for d in definition["devices"]}
    pos = p["position"]
    if len(nodes) != len(definition["devices"]) or set(nodes) != set(pos):
        raise ValueError("Place each original instrument strictly once")
    H = 625
    root = canvas(p, H)
    rect(root, 46, 128, 584, 374, PALE[0], GRID, 1, 7)
    rect(root, 653, 128, 299, 374, PALE[2], GRID, 1, 7)
    word(root, 60, 154, p["setup_heading"], 548, 18, INK, 700, max_rows=1)
    for key, (x, y, w, h) in pos.items():
        if not (56 <= x < x + w <= 616 and 175 <= y < y + h <= 474):
            raise ValueError("Apparatus device exceeds the defined panel")
    ports = {
        (k, o): (port(pos[k], v), v)
        for k, d in nodes.items()
        for o, v in d["ports"].items()
    }
    connected = {}
    for channel in definition["links"]:
        key = channel["id"]
        a, b = tuple(channel["out"]), tuple(channel["in"])
        A, P = ports[a]
        B, Q = ports[b]
        typ = channel["material"]
        if (
            key in connected
            or P["type"] != typ
            or Q["type"] != typ
            or P["sense"] not in ("out", "both")
            or Q["sense"] not in ("in", "both")
        ):
            raise ValueError(
                "Original apparatus link has a mismatched direction or medium"
            )
        via = [tuple(map(numeric, q)) for q in p.get("route", {}).get(key, [])]
        if any(not (46 <= x <= 630 and 128 <= y <= 502) for x, y in via):
            raise ValueError("A connection exceeds the apparatus panel")
        path = [A, *via, B]
        c, style = TYPES[typ]
        arrow(g(root, "line-" + key), path, c, 2.2, dash=style)
        connected[key] = {"from": list(a), "to": list(b), "medium": typ, "path": path}
    for key, n in nodes.items():
        xx, yy, w, h = pos[key]
        item = g(root, "apparatus-" + key)
        color = BLUE if n.get("type") == "meter" else JADE
        rect(item, xx, yy, w, h, WHITE, color, 1.6, 5)
        word(
            item,
            xx + w / 2,
            yy + h / 2 + 4,
            n["label"],
            w - 10,
            15,
            INK,
            700,
            "middle",
            2,
        )
        for p0 in n["ports"]:
            xy, c = ports[key, p0]
            circle(item, *xy, 3.0, TYPES[c["type"]][0], WHITE, 0.65)
    measurement = src.at("measured-channel", p["record"])
    link = connected[measurement["channel"]]
    if link["to"] != measurement["recording_port"]:
        raise ValueError("Recorded values are linked to a different receiving port")
    table = measurement["table"]
    points = []
    keys = set()
    for i, row in src.table(table).items():
        if any(
            k not in row or text(row[k]) != text(v)
            for k, v in table.get("where", {}).items()
        ):
            continue
        name = src.cell("reading-" + str(i), table, i, table["id"])
        if name in keys or name in (None, ""):
            raise ValueError("Missing or repeated original calibration observation")
        keys.add(name)
        x = numeric(src.cell("reading-" + str(i), table, i, table["x"]))
        y = numeric(src.cell("reading-" + str(i), table, i, table["y"]))
        points.append([name, x, y, i])
    if not points:
        raise ValueError(
            "No confirmed instrument readings under the original selection"
        )
    lo, hi, ticks = scale(min(q[1] for q in points), max(q[1] for q in points), 3)
    a, b, ys = scale(min(q[2] for q in points), max(q[2] for q in points), 3)
    sx = lambda x: 709 + (x - lo) / (hi - lo) * 210
    sy = lambda y: 421 - (y - a) / (b - a) * 187
    word(root, 667, 156, measurement["title"], 270, 17, INK, 700, max_rows=1)
    word(root, 670, 208, measurement["y_label"], 253, 14, MUTE, max_rows=1)
    for t in ticks:
        x = sx(t)
        poly(root, [(x, 234), (x, 423)], GRID, 0.8)
        word(root, x, 442, f"{t:g}", 60, 13, MUTE, align="middle", max_rows=1)
    for t in ys:
        y = sy(t)
        poly(root, [(706, y), (920, y)], GRID, 0.8)
        word(root, 703, y + 4, f"{t:g}", 64, 13, MUTE, align="end", max_rows=1)
    for name, x, y, i in points:
        circle(g(root, "reading-" + str(i)), sx(x), sy(y), 5.0, BLUE, WHITE, 1)
    word(root, 812, 476, measurement["x_label"], 245, 15, INK, 700, "middle", 1)
    for j, key in enumerate(dict.fromkeys(x["medium"] for x in connected.values())):
        xx = 52 + j * 225
        color, pat = TYPES[key]
        arrow(root, [(xx, 543), (xx + 44, 543)], color, 2.1, dash=pat)
        word(root, xx + 57, 548, p["legend"][key], 154, 15, MUTE, max_rows=1)
    save(root, out, p, H)
    return {
        "channels": connected,
        "measurement_channel": measurement["channel"],
        "source_readings": points,
        "display_scale": {"x": [lo, hi], "y": [a, b]},
    }
