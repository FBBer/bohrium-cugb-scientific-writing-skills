"""Plot original observations, supplied references and signed residuals with a common covariate."""

from math import log10
from sourceio import number, norm
from vectorpage import (
    start,
    finish,
    group,
    label,
    path,
    ellipse,
    box,
    chart_axis,
    TEAL,
    BLUE,
    ORANGE,
    GRID,
    MUTE,
    INK,
    PAPER,
)


def build(plan, sources, out):
    data = plan["data"]
    fields = data["fields"]
    sources.refs("axis-and-reference-definition", plan["definition"])
    used = set()
    records = []
    for i, row in sources.table(data).items():
        if any(norm(row[k]) != norm(v) for k, v in data.get("where", {}).items()):
            continue
        data_values = {
            k: sources.cell(f"reading-{i}", data, i, f) for k, f in fields.items()
        }
        reading_id = data_values.get("id", i)
        if reading_id in used or reading_id in (None, ""):
            raise ValueError("Resolve duplicate or empty original IDs")
        used.add(reading_id)
        vals = {
            k: (
                None
                if norm(data_values[k]) in ("", "NA", "NaN", "None")
                else number(data_values[k])
            )
            for k in ("x", "observed", "reference")
        }
        if vals["x"] is None:
            raise ValueError("Original row lacks its horizontal position")
        if plan.get("yscale") == "log" and any(
            v is not None and v <= 0 for k, v in vals.items() if k != "x"
        ):
            raise ValueError("Log scale cannot include a zero or negative source value")
        if plan.get("residual") == "log_ratio" and any(
            v is not None and v <= 0 for k, v in vals.items() if k != "x"
        ):
            raise ValueError("A log ratio requires positive observations and reference")
        y, f = vals["observed"], vals["reference"]
        residual = (
            None
            if y is None or f is None
            else (log10(y) - log10(f))
            if plan.get("residual") == "log_ratio"
            else y - f
        )
        records.append({"id": reading_id, "row": i, **vals, "residual": residual})
    if not records:
        raise ValueError("No source rows selected")
    visible = [
        v[k] for v in records for k in ("observed", "reference") if v[k] is not None
    ]
    errors = [v["residual"] for v in records if v["residual"] is not None]
    if not visible or not errors:
        raise ValueError(
            "At least one matched observation and one reference are needed"
        )
    xa, xb, xt = chart_axis(
        min(v["x"] for v in records), max(v["x"] for v in records), 6
    )
    lg = plan.get("yscale") == "log"
    transform = log10 if lg else number
    ya, yb, yt = chart_axis(
        min(map(transform, visible)), max(map(transform, visible)), 5
    )
    if lg:
        ya, yb = (
            float(int(min(map(transform, visible)) // 1)),
            float(int(-(-max(map(transform, visible)) // 1))),
        )
        if ya == yb:
            yb = ya + 1
        yt = list(range(int(ya), int(yb) + 1, max(1, (int(yb - ya) + 4) // 5)))
        if int(yb) not in yt:
            yt.append(int(yb))
    ra, rb, rt = chart_axis(min(0, *errors), max(0, *errors), 4)
    L, R = 143, 951
    ym, yp = 160, 382
    rm, rp = 490, 653
    H = 803
    X = lambda v: L + (v - xa) / (xb - xa) * (R - L)
    Y = lambda v: yp - (transform(v) - ya) / (yb - ya) * (yp - ym)
    E = lambda v: rp - (v - ra) / (rb - ra) * (rp - rm)
    root = start(plan, H)
    label(root, 57, 135, plan["value_label"], 17, 858, INK, 700, rows=1)
    label(root, 57, 458, plan["residual_label"], 17, 858, INK, 700, rows=1)
    subplot = group(root, "measurement-scale")
    residual_plot = group(root, "residual-scale")
    for x in xt:
        xx = X(x)
        for g, a, b in ((subplot, ym, yp), (residual_plot, rm, rp)):
            path(g, [(xx, a), (xx, b)], GRID, 1)
        label(root, xx, rp + 23, f"{x:g}", 15, 80, MUTE, align="middle", rows=1)
    for v in yt:
        value = 10**v if lg else v
        py = Y(value)
        path(subplot, [(L, py), (R, py)], GRID, 1)
        label(subplot, L - 9, py + 5, f"{value:g}", 15, 78, MUTE, align="end", rows=1)
    for v in rt:
        e = E(v)
        path(
            residual_plot,
            [(L, e), (R, e)],
            MUTE if abs(v) < 1e-9 else GRID,
            1.65 if abs(v) < 1e-9 else 1,
        )
        label(residual_plot, L - 9, e + 5, f"{v:g}", 15, 83, MUTE, align="end", rows=1)
    sorted_records = sorted(records, key=lambda r: r["x"])
    segment = []
    for r in [*sorted_records, {"reference": None}]:
        if r["reference"] is None:
            if plan.get("join_reference") and len(segment) > 1:
                path(subplot, segment, BLUE, 1.8, "6 4")
            segment = []
        else:
            segment.append((X(r["x"]), Y(r["reference"])))
    if plan.get("join_reference") and len(set(v["x"] for v in records)) < len(records):
        raise ValueError(
            "Select a unique design position before joining reference points"
        )
    for r in records:
        tag = str(r["row"])
        x = X(r["x"])
        g = group(subplot, "reading-" + tag)
        h = group(residual_plot, "residual-" + tag)
        if r["reference"] is not None:
            ellipse(g, x, Y(r["reference"]), 3.4, 3.4, PAPER, BLUE, 1.4)
        if r["observed"] is not None:
            ellipse(g, x, Y(r["observed"]), 4.4, 4.4, TEAL, PAPER, 0.85)
        if r["residual"] is not None:
            y = E(r["residual"])
            color = TEAL if r["residual"] >= 0 else ORANGE
            path(h, [(x, E(0)), (x, y)], color, 1.35)
            ellipse(h, x, y, 4.2, 4.2, color, PAPER, 0.75)
        else:
            label(
                h,
                x,
                rm - 9,
                plan.get("missing_label", "未配对"),
                13,
                90,
                MUTE,
                align="middle",
                rows=1,
            )
    label(root, 536, rp + 48, plan["x_label"], 16, 701, INK, 700, "middle", 1)
    g = group(root, "legend")
    ellipse(g, 57, H - 74, 4.3, 4.3, TEAL)
    label(g, 72, H - 69, plan["observed_label"], 15, 281, MUTE, rows=1)
    if plan.get("join_reference"):
        path(g, [(376, H - 74), (410, H - 74)], BLUE, 1.7, "6 4")
    ellipse(g, 393, H - 74, 3.5, 3.5, PAPER, BLUE, 1.5)
    label(g, 423, H - 69, plan["reference_label"], 15, 530, MUTE, rows=1)
    finish(root, plan, H, out)
    return {
        "x_limits": [xa, xb],
        "observation_scale": "log10" if lg else "linear",
        "measurements": records,
        "residual_formula": "log10(observed/reference)"
        if plan.get("residual") == "log_ratio"
        else "observed-reference",
        "missing_pairs": sum(v["residual"] is None for v in records),
    }
