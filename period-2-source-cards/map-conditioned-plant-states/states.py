"""Draw a small evidence-linked pathway next to explicit conditions and reported observations."""

from vector import *

KINDS = {
    "activates": ("arrow", JADE),
    "inhibits": ("bar", OCHRE),
    "transports": ("arrow", BLUE),
    "observed-later": ("arrow", BLUE),
    "associated": ("none", MUTE),
    "binds": ("none", JADE),
}


def geometry(xywh, other):
    x, y, w, h = xywh
    cx = x + w / 2
    cy = y + h / 2
    dx = other[0] - cx
    dy = other[1] - cy
    if abs(dx) + abs(dy) < 1e-8:
        raise ValueError("Coincident biological state centres")
    z = 1 / max(abs(dx) / (w / 2), abs(dy) / (h / 2))
    return (cx + dx * z, cy + dy * z)


def build(root, out, p, L):
    H = int(p.get("height", 665))
    s = art(p, H)
    boxes = {}
    node_map = {}
    for panel in p.get("regions", []):
        for fact in L.refs(panel["id"], panel["source"], "compartment or condition"):
            if (
                isinstance(fact, dict)
                and "label" in fact
                and fact["label"] != panel["label"]
            ):
                raise ValueError("Region label contradicts source")
        x, y, w, h = panel["rect"]
        z = group(s, panel["id"])
        rect(z, x, y, w, h, panel.get("fill", "#eff5ef"), GRID, 1, 9)
        text(z, x + 12, y + 22, panel["label"], 16, w - 24, MUTE, True, maxlines=1)
    for n in p["entities"]:
        key = n["id"]
        x, y, w, h = n["rect"]
        if (
            key in boxes
            or min(w, h) <= 0
            or x < 30
            or y < 100
            or x + w > 630
            or y + h > H - 92
        ):
            raise ValueError("State is duplicated or outside the biological panel")
        for fact in L.refs(key, n["source"], "entity or observed state"):
            if isinstance(fact, dict) and any(
                fact[prop] != n.get(prop)
                for prop in ("id", "label", "kind")
                if prop in fact
            ):
                raise ValueError("Entity contradicts the original state")
        boxes[key] = n["rect"]
        node_map[key] = n
    edges = []
    for it in p["links"]:
        k = it["id"]
        raw = L.refs(k, it["source"], "relationship and scope")
        a, b = it["from"], it["to"]
        typ = it["kind"]
        certainty = it["evidence"]
        for f in raw:
            if isinstance(f, dict) and any(
                f[prop] != it.get(prop)
                for prop in ("from", "to", "kind", "evidence", "label")
                if prop in f
            ):
                raise ValueError("Relationship contradicts the original record")
        if (
            a not in boxes
            or b not in boxes
            or certainty not in ("observed", "supported", "hypothesis")
        ):
            raise ValueError("Unresolved relation or evidence level")
        mark, col = KINDS[typ]
        x, y, w, h = boxes[a]
        xx, yy, ww, hh = boxes[b]
        via = it.get("via", [])
        start = geometry(boxes[a], via[0] if via else (xx + ww / 2, yy + hh / 2))
        stop = geometry(boxes[b], via[-1] if via else (x + w / 2, y + h / 2))
        g = group(s, k)
        route(
            g,
            [start, *[tuple(v) for v in via], stop],
            col,
            mark,
            "7 5" if certainty == "hypothesis" or typ == "associated" else None,
        )
        if it.get("label"):
            tx, ty = it.get(
                "label_at", [(start[0] + stop[0]) / 2, (start[1] + stop[1]) / 2 - 9]
            )
            text(g, tx, ty, it["label"], 14, 173, col, anchor="middle", maxlines=2)
        edges.append(
            {
                "id": k,
                "from": a,
                "to": b,
                "kind": typ,
                "evidence": certainty,
                "end_mark": mark,
            }
        )
    for k, bb in boxes.items():
        x, y, w, h = bb
        n = node_map[k]
        g = group(s, k)
        col = n.get("color", JADE)
        rect(
            g,
            x,
            y,
            w,
            h,
            n.get("fill", "#dfede8"),
            col,
            1.6,
            14 if n.get("kind", "entity") == "entity" else 3,
        )
        lab = wrap(n["label"], 17, w - 15)
        base = y + h / 2 + 6 - (len(lab) - 1) * 11
        text(g, x + w / 2, base, "\n".join(lab), 17, w - 12, INK, True, "middle", 3)
    ds = p["observations"]
    rows = L.table(ds)
    selected = ds.get("rows")
    col = [ds["condition"], ds["outcome"], ds["status"]]
    if selected is not None and (
        len(set(selected)) != len(selected)
        or not set(selected) <= set(r for r, _ in rows)
    ):
        raise ValueError("Unrecognized observation rows")
    records = [(rn, r) for rn, r in rows if selected is None or rn in selected]
    if not 0 < len(records) <= 6:
        raise ValueError("Select one to six source observations per panel")
    right = 659
    top = 156
    last = H - 127
    step = min(77, (last - top) / len(records))
    text(s, right, 123, p["panel_title"], 21, 299, INK, True, maxlines=1)
    seen = set()
    registry = []
    for i, (rn, row) in enumerate(records):
        g = group(s, "observation-" + str(rn))
        vals = [str(L.cell(g.get("id"), ds, rn, k)) for k in col]
        cond, obs, code = vals
        if not all(x.strip() and x != "None" for x in vals):
            raise ValueError("Missing observation field")
        if (cond, obs) in seen:
            raise ValueError(
                "Ambiguous repeated condition: retain replicate or time identifiers"
            )
        seen.add((cond, obs))
        conf = p["legend"].get(code)
        if conf is None:
            raise ValueError("Source state lacks a legend: " + code)
        y = top + i * step
        points(g, [(right, y - 12), (958, y - 12)], GRID, 1)
        dot(g, right + 4, y + 9, 4, conf["color"])
        text(g, right + 16, y + 13, cond, 16, 281, INK, True, maxlines=1)
        text(g, right + 16, y + 39, obs, 16, 280, MUTE, maxlines=2)
        registry.append(
            {"row": rn, "condition": cond, "observation": obs, "state": code}
        )
    gg = group(s, "matrix-legend")
    y = H - 96
    off = right
    for code, conf in p["legend"].items():
        lab = conf["label"]
        w = measure(lab, 14) + 23
        if off + w > 965:
            off = right
            y += 20
        dot(gg, off + 3, y - 4, 3.7, conf["color"])
        text(gg, off + 13, y, lab, 14, max(w - 10, 24), MUTE, maxlines=1)
        off += w
    if p.get("limit"):
        lim = p["limit"]
        L.refs("scope", lim["source"], "interpretation limit")
        text(group(s, "scope"), 46, H - 64, lim["text"], 16, 591, MUTE, maxlines=2)
    footer(s, p, H)
    store_svg(s, out)
    return {"edges": edges, "observations": registry, "legend": p["legend"]}
