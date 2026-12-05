"""Draw named instrument ports, routed channels and an experimental reading sequence."""

from drawing import *

STYLES = {
    "sample": (TEAL, None),
    "fluid": (TEAL, None),
    "optical": (ORANGE, "8 4"),
    "signal": (BLUE, "3 4"),
    "mechanical": (MUTE, "10 4"),
}


def build(root, out, p, ev):
    z = frame(p["title"], p.get("subtitle", ""), 600)
    ports = {}
    items = []
    bindings = []
    for c in p["components"]:
        k = c["id"]
        x, y, w, h = c["rect"]
        if k in items or min(x, y, w, h) < 0 or x + w > 975 or y + h > 400:
            raise ValueError("Component geometry or identity is invalid")
        items.append(k)
        bindrefs(ev, k, c["source"], "component identity and position")
        for name, v in c["ports"].items():
            f = v.get("offset", 0.5)
            s = v["side"]
            if not 0 <= f <= 1 or v["type"] not in STYLES:
                raise ValueError("Invalid port")
            ports[k, name] = (
                dict(
                    W=(x, y + h * f),
                    E=(x + w, y + h * f),
                    N=(x + w * f, y),
                    S=(x + w * f, y + h),
                )[s],
                v,
            )
    for channel in p["channels"]:
        k = channel["id"]
        typ = channel["type"]
        a, u = ports[tuple(channel["from"])]
        b, v = ports[tuple(channel["to"])]
        if (
            u["type"] != typ
            or v["type"] != typ
            or u.get("direction") == "in"
            or v.get("direction") == "out"
        ):
            raise ValueError(
                "Port type or direction disagrees with routed channel " + k
            )
        if a == b:
            raise ValueError("Coincident ports")
        facts = bindrefs(ev, k, channel["source"], "channel medium and direction")
        route = [*channel["from"], *channel["to"], typ]
        for fact in facts:
            if (
                isinstance(fact, dict)
                and all(f in fact for f in ("from", "to", "type"))
                and [*fact["from"], *fact["to"], fact["type"]] != route
            ):
                raise ValueError("Source circuit endpoints disagree")
            if (
                isinstance(fact, list)
                and len(fact) == 5
                and fact[-1] in STYLES
                and fact != route
            ):
                raise ValueError("Source circuit endpoints disagree")
        color, dash = STYLES[typ]
        g = el(z, "g", id=k)
        via = channel.get("via", [])
        arrow(g, [a, *via, b], color, channel.get("end", "arrow"), dash)
        if channel.get("label"):
            xy = channel.get("label_at", [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 12])
            text(g, *xy, channel["label"], 17, color, anchor="middle")
        bindings.append({f: channel[f] for f in ("id", "type", "from", "to")})
    for c in p["components"]:
        x, y, w, h = c["rect"]
        cx = x + w / 2
        cy = y + h / 2
        g = el(z, "g", id=c["id"])
        kind = c.get("kind", "device")
        if kind == "reservoir":
            path(g, [(x, y), (x, y + h), (x + w, y + h), (x + w, y)], INK, 2.6)
            box(g, x + 2, y + h * 0.55, w - 4, h * 0.45 - 2, "#afd9d6")
            path(g, [(x + 2, y + h * 0.55), (x + w - 2, y + h * 0.55)], TEAL, 2)
        elif kind == "gauge":
            r = min(w, h) / 2 - 5
            circ(g, cx, cy, r, "#edf2ea", INK, 2)
            path(g, [(cx, cy), (cx + 0.54 * r, cy - 0.56 * r)], ORANGE, 3)
            circ(g, cx, cy, 3, INK)
        elif kind == "valve":
            el(
                g,
                "polygon",
                points=f"{x},{y} {x + w},{y + h} {x + w},{y} {x},{y + h}",
                fill=LIGHT,
                stroke=INK,
                stroke_width=2,
            )
            path(g, [(cx, cy), (cx, y - 12), (cx + 14, y - 12)], INK, 2)
        else:
            box(g, x, y, w, h, "#f0f5f1", INK, 1.8, 6)
            if kind == "readout":
                box(g, x + 9, y + 9, w - 18, h - 18, "#d9e9e4", TEAL, 1, 4)
                text(
                    g,
                    cx,
                    cy + 6,
                    c.get("display", "Δ"),
                    19,
                    INK,
                    True,
                    "middle",
                    w - 15,
                )
            elif kind == "emitter":
                circ(g, cx - 8, cy, 10, "#ecc477", ORANGE, 2)
                path(g, [(cx + 9, cy), (cx + 26, cy)], ORANGE, 2)
            elif kind == "detector":
                path(
                    g, [(cx - 17, cy + 12), (cx, cy - 12), (cx + 17, cy + 12)], BLUE, 2
                )
            else:
                text(
                    g, cx, cy + 6, c.get("symbol", ""), 19, INK, True, "middle", w - 12
                )
        text(g, cx, y + h + 27, c["label"], 18, INK, True, "middle", w + 44)
        for name in c["ports"]:
            xy, v = ports[c["id"], name]
            circ(g, *xy, 3.5, STYLES[v["type"]][0])
    steps = p.get("steps", [])
    section = el(z, "g", id="technical-route")
    if len(steps) > 5:
        raise ValueError("Use a second panel for a longer procedure")
    for i, step in enumerate(steps):
        bindrefs(ev, f"step-{i + 1}", step["source"], "procedure order")
        section_item = el(section, "g", id=f"step-{i + 1}")
        w = 903 / max(1, len(steps))
        x = 46 + i * w
        path(section_item, [(x, 430), (x + w - 18, 430)], TEAL, 2)
        text(section_item, x, 462, step["label"], 18, INK, True, maxw=w - 15)
        if step.get("detail"):
            text(section_item, x, 494, step["detail"], 16, MUTE, maxw=w - 15)
    foot(z, p.get("caption", ""), 600)
    save(z, out)
    return {
        "components": items,
        "channels": bindings,
        "sequence": [s["label"] for s in steps],
    }
