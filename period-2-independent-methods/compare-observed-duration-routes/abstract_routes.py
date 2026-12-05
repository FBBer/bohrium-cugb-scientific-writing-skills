"""Build a graphical abstract of two observed routes and the limits of their inference."""

from statistics import median, quantiles
from sourceio import number, norm
from vectorpage import (
    start,
    finish,
    group,
    label,
    box,
    path,
    ellipse,
    arrow,
    chart_axis,
    PALE,
    TEAL,
    BLUE,
    ORANGE,
    GRID,
    MUTE,
    INK,
    PAPER,
)


def build(plan, sources, out):
    basis = plan["cohorts"]
    d = plan["data"]
    fields = d["fields"]
    method = plan["timing"]
    rule = number(basis["threshold"])
    sources.refs("duration-and-observation-definition", basis["definition"])
    for part in ("hypothesis", "recording", "boundary"):
        sources.refs(part, plan[part]["source"])
    groups = [[], []]
    unavailable = []
    for i, row in sources.table(d).items():
        if any(norm(row[c]) != norm(v) for c, v in d.get("where", {}).items()):
            continue
        values = [
            sources.cell("original-" + str(i), d, i, fields[k])
            for k in ("first", "next")
        ]
        if any(norm(v) in ("", "NA", "NaN", "None") for v in values):
            unavailable.append(i)
            continue
        a, b = map(number, values)
        if a < 0 or b < 0:
            raise ValueError("Time intervals require nonnegative original observations")
        groups[int(a >= rule)].append({"start": a, "delay": b, "row": i})
    results = []
    for name, rows in zip(basis["labels"], groups, strict=True):
        if len(rows) < 2:
            raise ValueError(
                "At least two complete observations are needed in each comparison route"
            )
        first = [v["start"] for v in rows]
        next = [v["delay"] for v in rows]
        lower, _, upper = quantiles(next, n=4, method="inclusive")
        results.append(
            {
                "group": name,
                "first_median": median(first),
                "next_median": median(next),
                "n": len(rows),
                "next_q1": lower,
                "next_q3": upper,
                "original_rows": [v["row"] for v in rows],
            }
        )
    lo, hi, xt = chart_axis(0, max(x["next_q3"] for x in results), 5)
    X = lambda v: 459 + (v - lo) / (hi - lo) * 430
    H = 702
    root = start(plan, H)
    box(root, 49, 124, 898, 85, PALE[2], None, r=8)
    label(root, 65, 152, plan["hypothesis"]["title"], 17, 862, TEAL, 700, rows=1)
    label(root, 65, 183, plan["hypothesis"]["text"], 18, 861, INK, rows=1)
    label(root, 50, 245, method["first_header"], 18, 307, MUTE, 700, rows=1)
    label(root, 444, 245, method["next_header"], 18, 494, MUTE, 700, rows=1)
    for i, (r, color) in enumerate(zip(results, (BLUE, TEAL))):
        y = 278 + i * 102
        g = group(root, "original-cohort-" + str(i + 1))
        box(g, 49, y - 7, 892, 81, PALE[i], None, r=7)
        label(g, 67, y + 22, r["group"], 17, 202, INK, 700, rows=1)
        label(g, 67, y + 50, f"n = {r['n']}", 15, 157, MUTE, rows=1)
        duration = (f"{r['first_median']:.2f}").rstrip("0").rstrip(".")
        label(
            g, 286, y + 35, duration + " " + method["unit"], 17, 129, INK, 700, rows=1
        )
        arrow(g, [(392, y + 37), (431, y + 37)], color, 1.7, end="open")
        low, high, med = (X(r[k]) for k in ("next_q1", "next_q3", "next_median"))
        box(g, low, y + 24, max(high - low, 1), 24, PAPER, color, 1.6, 2)
        path(g, [(med, y + 18), (med, y + 54)], color, 2.8)
        label(g, med, y + 14, f"{r['next_median']:g}", 16, 82, color, 700, "middle", 1)
    axis = 482
    path(root, [(459, axis), (889, axis)], MUTE, 1.2)
    for tick in xt:
        x = X(tick)
        path(root, [(x, axis - 4), (x, axis + 5)], MUTE, 1.2)
        label(root, x, axis + 24, f"{tick:g}", 14, 68, MUTE, align="middle", rows=1)
    label(
        root,
        672,
        axis + 50,
        method["next_axis"] + "（" + method["unit"] + "）",
        16,
        421,
        INK,
        align="middle",
        rows=1,
    )
    label(root, 50, 560, plan["recording"]["text"], 16, 901, INK, rows=2)
    label(
        group(root, "boundary"),
        50,
        612,
        plan["boundary"]["text"],
        16,
        901,
        MUTE,
        rows=2,
    )
    finish(root, plan, H, out)
    return {
        "groups": results,
        "threshold": rule,
        "threshold_split": "first<threshold; first>=threshold",
        "excluded_incomplete": unavailable,
        "difference_in_wait_medians": results[1]["next_median"]
        - results[0]["next_median"],
        "scope": plan["boundary"]["text"],
    }
