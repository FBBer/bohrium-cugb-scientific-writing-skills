"""Show original point estimates, asymmetric intervals and exact source row references."""

from math import log
from materials import decimal, number, plain
from plate import (
    INK,
    SLATE,
    GREEN,
    BLUE,
    OCHRE,
    RULE,
    PALE,
    dot,
    group,
    label,
    linear_ticks,
    page,
    rect,
    save,
    scaled,
    trace,
)


def build(plan, src, out):
    config = plan["table"]
    semantics = src.fact("estimate-and-interval-definition", plan["definition"])
    reference = decimal(semantics["reference"])
    unit = semantics["unit"]
    if semantics["scale"] not in {"linear", "ratio"}:
        raise ValueError(
            "Explicitly distinguish a linear estimate and a positive ratio axis"
        )
    is_ratio = semantics["scale"] == "ratio"
    to_axis = (lambda v: log(number(v))) if is_ratio else number
    names = set()
    rows = []
    absent = (None, "", "NA", "not reported")
    for idx, q in src.selected_rows("original-estimate-row", config, plan["fields"]):
        if plain(q["unit"]) != plain(unit):
            raise ValueError("Original interval rows use incompatible scientific units")
        key = str(q["id"]).strip()
        if not key or key == "None" or key in names:
            raise ValueError("Use a unique original estimate row label")
        names.add(key)
        if q.get("n") not in absent:
            size = decimal(q["n"])
            if size < 1 or size != int(size):
                raise ValueError("Original sample counts must be positive integers")
        observed = [q[k] for k in ("estimate", "lower", "upper")]
        if all(x in absent for x in observed):
            rows.append(
                {
                    "source_row": idx,
                    "id": key,
                    "label": q["label"],
                    "n": q.get("n"),
                    "values": None,
                }
            )
            continue
        if any(x in absent for x in observed):
            raise ValueError(
                "Show missing uncertainty explicitly instead of presenting a made-up interval"
            )
        middle, low, high = map(decimal, observed)
        if not low <= middle <= high or is_ratio and min(reference, low) <= 0:
            raise ValueError(
                "An interval is reversed, excludes its estimate, or is nonpositive on a ratio axis"
            )
        rows.append(
            {
                "source_row": idx,
                "id": key,
                "label": q["label"],
                "n": q.get("n"),
                "values": [str(middle), str(low), str(high)],
                "reference_within": low <= reference <= high,
            }
        )
    axes = [reference, *(decimal(w) for r in rows if r["values"] for w in r["values"])]
    if len(axes) == 1 or not 1 <= len(rows) <= 15:
        raise ValueError(
            "Show between one and fifteen source strata with at least one reported interval"
        )
    if is_ratio:
        ticks = [decimal(v) for v in semantics["ticks"]]
        if (
            len(ticks) < 2
            or ticks != sorted(set(ticks))
            or ticks[0] <= 0
            or min(axes) < ticks[0]
            or max(axes) > ticks[-1]
        ):
            raise ValueError(
                "Original ratio-axis ticks must contain the plotted values and reference"
            )
        labels = [str(v.normalize()) for v in ticks]
        tick = [to_axis(t) for t in ticks]
        lo, hi = tick[0], tick[-1]
    else:
        lo, hi, tick = linear_ticks(min(map(number, axes)), max(map(number, axes)))
        labels = [f"{v:g}" for v in tick]
    start = 172
    height = max(568, start + 48 * len(rows) + 168)
    r = page(plan, height)
    plot_lo, plot_hi = 344, 726
    px = lambda z: scaled(z, (lo, hi), (plot_lo, plot_hi))
    plot_bottom = start + len(rows) * 48 + 2
    label(r, 48, 137, plan["group_label"], 278, 17, INK, True)
    label(r, 768, 137, semantics["interval_name"], 187, 16, INK, True)
    label(r, 537, 137, plan["axis_label"], 384, 16, INK, True, "middle")
    for i in range(len(rows)):
        if i % 2 == 0:
            rect(r, 43, start + i * 48 - 8, 915, 48, "#EDF4ED", radius=3)
    for x, marking in zip(tick, labels):
        loc = px(x)
        trace(r, [(loc, 160), (loc, plot_bottom)], RULE, 0.95)
        label(r, loc, plot_bottom + 23, marking, 68, 14, SLATE, align="middle")
    x_ref = px(to_axis(reference))
    trace(
        group(r, "reference-value"),
        [(x_ref, 160), (x_ref, plot_bottom)],
        SLATE,
        1.7,
        "6 4",
    )
    for i, q in enumerate(rows):
        y = start + 14 + i * 48
        group_ = group(r, "estimate-row-" + str(q["source_row"]))
        label(group_, 52, y + 4, q["label"], 268, 16, INK, True, max_lines=2)
        if q["values"] is None:
            label(group_, 771, y + 4, plan["missing_label"], 174, 14, SLATE)
            continue
        value, lower, upper = q["values"]
        xx, a, b = (px(to_axis(s)) for s in q["values"])
        color = BLUE if q["reference_within"] else GREEN
        trace(group_, [(a, y), (b, y)], color, 2.25)
        for k in (a, b):
            trace(group_, [(k, y - 5), (k, y + 5)], color, 1.4)
        dot(group_, xx, y, 5.2, color)
        label(group_, 769, y + 1, f"{value}   [{lower}, {upper}]", 181, 14, INK)
        if q["n"] not in absent:
            label(group_, 769, y + 17, f"n = {q['n']}", 170, 12, SLATE)
    label(r, 50, height - 105, plan["interpretation"], 900, 15, INK, max_lines=2)
    label(
        r,
        50,
        height - 68,
        plan["reference_note"].format(reference=reference),
        897,
        14,
        SLATE,
    )
    save(r, out, plan, height)
    return {
        "observations": rows,
        "reference": str(reference),
        "unit": unit,
        "source_interval": semantics["interval_name"],
        "axis_type": semantics["scale"],
        "tick_labels": labels,
    }
