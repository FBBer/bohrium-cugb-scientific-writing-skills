"""Turn an explicitly selected comparison into a graphical abstract with a visible denominator."""

import statistics, math
from drawing import *
from measured import values, num, ticks


def build(root, out, p, ev):
    d = p["data"]
    rows = values(root, d, ev, ["group", "y"], "datum-")
    groups = {}
    excluded = []
    for r in rows:
        if r.get("group") is None or r.get("y") is None:
            excluded.append(r["source_row"])
            continue
        groups.setdefault(str(r["group"]), []).append((num(r["y"]), r["source_row"]))
    order = p.get("groups", list(groups))
    a, b = p["comparison"]
    if (
        not set((a, b)) <= set(order)
        or len(order) != len(set(order))
        or any(k not in groups for k in order)
        or a == b
    ):
        raise ValueError("Identify distinct original comparison groups")
    method = p.get("statistic", "mean")
    stat = {"mean": statistics.mean, "median": statistics.median}[method]
    stats = {k: stat(y for y, _ in groups[k]) for k in order}
    dif = stats[b] - stats[a]
    n = int(p.get("decimals", 2))
    z = frame(p["title"], p.get("subtitle", ""), 610)
    g = el(z, "g", id="study")
    bindrefs(ev, "study", p["design"]["source"], "study design")
    text(g, 45, 155, p["design"]["title"], 21, TEAL, True, maxw=235)
    text(g, 45, 204, p["design"]["summary"], 19, INK, maxw=222)
    text(g, 45, 351, p["design"].get("unit", ""), 17, MUTE, maxw=222)
    pts = [y for k in order for y, _ in groups[k]]
    lo = min(pts)
    hi = max(pts)
    gap = (hi - lo) * 0.08 if hi != lo else 0.5
    lo -= gap
    hi += gap
    Y = lambda v: 390 - (v - lo) / (hi - lo) * 200
    g = el(z, "g", id="primary-evidence")
    text(g, 309, 155, p.get("axis_label", d["y"]), 19, INK, True, maxw=344)
    left = 340
    right = 630
    for v in ticks(lo, hi):
        y = Y(v)
        path(g, [(left, y), (right, y)], "#dbe6df", 1)
        text(g, left - 9, y + 5, f"{v:g}", 15, MUTE, anchor="end")
    for i, label in enumerate(order):
        mid = left + (i + 0.5) * (right - left) / len(order)
        color = [TEAL, BLUE, ORANGE, "#916c95"][i % 4]
        gg = el(g, "g", id="group-" + str(i + 1))
        placed = []
        room = (right - left) / len(order) * 0.43
        spread = [0.0] + [
            sign * v * 4.8 for v in range(1, int(room / 4.8) + 1) for sign in (-1, 1)
        ]
        for j, (val, row) in enumerate(sorted(groups[label])):
            yy = Y(val)
            off = next(
                (
                    u
                    for u in spread
                    if all((u - v) ** 2 + (yy - y) ** 2 >= 9.4**2 for v, y in placed)
                ),
                None,
            )
            if off is None:
                raise ValueError(
                    "Too many coincident points to distinguish; split the figure into panels or use a case-specific native plot"
                )
            placed.append((off, yy))
            circ(
                el(gg, "g", id="datum-" + str(row)),
                mid + off,
                Y(val),
                4.6,
                color,
                "#ffffff",
                0.8,
            )
        yy = Y(stats[label])
        path(gg, [(mid - 18, yy), (mid + 18, yy)], INK, 3)
        name = p.get("labels", {}).get(label, label)
        text(
            gg,
            mid,
            426,
            name,
            16,
            INK,
            True,
            "middle",
            maxw=(right - left) / len(order) - 4,
        )
        text(gg, mid, 455, "n = " + str(len(groups[label])), 15, MUTE, anchor="middle")
    gg = el(z, "g", id="comparison")
    box(gg, 681, 175, 275, 239, "#eaf2eb", rx=10)
    text(
        gg, 699, 214, p.get("comparison_title", "Difference"), 19, TEAL, True, maxw=246
    )
    text(gg, 699, 284, f"{dif:+.{n}f}".replace("-", "−"), 45, INK, True, maxw=240)
    text(gg, 699, 330, p.get("comparison_label", b + " − " + a), 17, INK, maxw=243)
    text(gg, 699, 378, p.get("stat_label", method), 15, MUTE, maxw=240)
    if p.get("limit"):
        bindrefs(ev, "boundary", p["limit"]["source"], "inference limit")
        text(z, 45, 508, p["limit"]["text"], 18, MUTE, maxw=903)
    foot(z, p.get("caption", ""), 610)
    save(z, out)
    return {
        "statistic": method,
        "group_estimates": stats,
        "group_n": {k: len(groups[k]) for k in order},
        "difference": {"from": a, "to": b, "value": dif},
        "excluded_rows": excluded,
        "not_selected_rows": [
            r for k in groups if k not in order for _, r in groups[k]
        ],
        "visualized_source_rows": [r for k in order for _, r in groups[k]],
    }
