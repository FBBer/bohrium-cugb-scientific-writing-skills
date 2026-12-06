"""Show original replicates alongside an explicitly defined sample distribution summary."""

from decimal import Decimal
from math import ceil, floor, log10
from source import exact, t
from graphic import (
    FG,
    SUB,
    TEAL,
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


def interpolated(values, p):
    rank = (len(values) - 1) * p
    a = int(rank)
    b = min(a + 1, len(values) - 1)
    return values[a] + (rank - a) * (values[b] - values[a])


def axis(a, b):
    a, b = float(a), float(b)
    if a == b:
        a, b = a - 1, b + 1
    unit = 10 ** floor(log10((b - a) / 5))
    inc = next(unit * s for s in (1, 2, 2.5, 5, 10) if unit * s >= (b - a) / 5)
    low, high = floor(a / inc), ceil(b / inc)
    return low * inc, high * inc, [j * inc for j in range(low, high + 1)]


def decimal_label(value):
    return format(value.normalize(), "f")


def build(p, src, out):
    form = src.get("summary-semantics", p["definitions"])
    if (
        form["quantiles"] != "linear_n_minus_1"
        or form["endpoints"] != "observed_min_max"
    ):
        raise ValueError("Use the documented quantile rule and explicit observed range")
    groups = {
        r["id"]: {"label": r["label"], "values": [], "missing": []}
        for r in form["order"]
    }
    if len(groups) != len(form["order"]) or not 2 <= len(groups) <= 4:
        raise ValueError("Show two to four original groups with distinct IDs")
    seen = set()
    for i, r in src.rows("original-observation", p["table"], p["fields"]):
        k = groups[r["group"]]
        ident = (r["group"], r["sample"])
        if not r["sample"] or ident in seen:
            raise ValueError(
                "Each true source replicate needs a unique group/sample identity"
            )
        if t(r["unit"]) != t(form["unit"]):
            raise ValueError(
                "The requested distributions use incompatible source units"
            )
        seen.add(ident)
        v = r["value"]
        if v in (None, "", "NA"):
            k["missing"].append(i)
        else:
            k["values"].append((i, exact(v), r["sample"]))
    if any(not g["values"] for g in groups.values()):
        raise ValueError(
            "Retain a separate explicit missing-result entry for groups without valid data"
        )
    all_values = [v for g in groups.values() for _, v, _ in g["values"]]
    lo, hi, ticks = axis(min(all_values), max(all_values))
    x = lambda v: 325 + (float(v) - lo) / (hi - lo) * 438
    H = 352 + len(groups) * 108
    root = deck(p, H)
    plot_bottom = 160 + len(groups) * 108
    txt(root, 48, 136, p["groups"], 260, 17, FG, True)
    txt(root, 550, 136, p["scale"], 426, 17, FG, True, "middle")
    txt(root, 784, 136, p["summary"], 171, 17, FG, True)
    for i, g0 in enumerate(groups.values()):
        if i % 2 == 0:
            block(root, 47, 160 + 108 * i, 905, 93, "#EBF3EB", rx=5)
    for tick in ticks:
        xx = x(tick)
        stroke(root, [(xx, 159), (xx, plot_bottom)], GRID, 0.95)
        txt(root, xx, plot_bottom + 23, f"{tick:g}", 66, 14, SUB, anchor="middle")
    displayed = []
    for j, (identity, g0) in enumerate(groups.items()):
        y = 189 + 108 * j
        v = sorted(q[1] for q in g0["values"])
        summary = [
            v[0],
            *[interpolated(v, Decimal(k)) for k in (".25", ".50", ".75")],
            v[-1],
        ]
        a, b, m, c, d = map(x, summary)
        color = TONES[j]
        lane = group(root, f"distribution-{j + 1}")
        txt(lane, 56, y + 7, g0["label"], 250, 18, FG, True, rows=2)
        txt(
            lane,
            57,
            y + 38,
            p["count_label"].format(observed=len(v), missing=len(g0["missing"])),
            249,
            14,
            SUB,
        )
        stroke(lane, [(a, y), (d, y)], color, 2)
        for h in (a, d):
            stroke(lane, [(h, y - 7), (h, y + 7)], color, 1.65)
        if c - b > 0.001:
            block(lane, b, y - 10, c - b, 20, PALE[j], color)
        stroke(lane, [(m, y - 12), (m, y + 12)], color, 2)
        track = [float("-inf")] * 6
        for row, val, key in sorted(g0["values"], key=lambda a: (a[1], a[0])):
            loc = x(val)
            slot = next((i for i, last in enumerate(track) if loc - last >= 8.1), None)
            if slot is None:
                raise ValueError(
                    "Split dense groups or use explicit multiplicity encoding"
                )
            track[slot] = loc
            dot_y = y + 20 + slot * 8.1
            circle(group(lane, f"observation-{row}"), loc, dot_y, 3.65, "white", color)
        txt(
            lane,
            786,
            y + 6,
            p["median_label"] + " " + decimal_label(summary[2]),
            168,
            15,
            color,
            True,
        )
        txt(
            lane,
            786,
            y + 31,
            f"[{decimal_label(summary[0])}, {decimal_label(summary[-1])}]",
            166,
            14,
            SUB,
        )
        displayed.append(
            {
                "id": identity,
                "summary": [str(w) for w in summary],
                "original_values": [[i, str(v), k] for i, v, k in g0["values"]],
                "missing_rows": g0["missing"],
            }
        )
    guide = src.get("interpretation", p["legend_source"])
    txt(root, 48, H - 100, guide, 903, 15, FG, rows=2)
    end(root, out, p, H)
    return {"groups": displayed, "axis_unit": form["unit"], "axis_scale": [lo, hi]}
