"""Create a graphical abstract with an auditable measured contrast at its center."""

from decimal import Decimal, InvalidOperation
from vectorpage import (
    start,
    finish,
    label,
    group,
    box,
    path,
    ellipse,
    chart_axis,
    PALE,
    BLUE,
    TEAL,
    ORANGE,
    INK,
    MUTE,
    GRID,
    PAPER,
)
from sourceio import number


def decimal(v):
    try:
        v = Decimal(str(v))
    except InvalidOperation as exc:
        raise ValueError("The original result is not numeric") from exc
    if not v.is_finite():
        raise ValueError("The original result is not finite")
    return v


def printable(v, d):
    return format(v, f".{d}f").rstrip("0").rstrip(".") if d else format(v, ".0f")


def build(p, sources, out):
    ap = p["comparison"]
    rows = ap["values"]
    if len(rows) != 2 or rows[0]["label"] == rows[1]["label"]:
        raise ValueError("A contrast needs two distinct comparable conditions")
    nums = []
    for i, r in enumerate(rows):
        metric = sources.take(f"compared-{i + 1}", r["source"])
        value_position = sources.records[-1]["locator"]
        nums.append(decimal(metric))
        if r.get("label_source"):
            source_label = sources.take(f"condition-{i + 1}", r["label_source"])
            label_position = sources.records[-1]["locator"]
            if (
                "row" in value_position
                and "row" in label_position
                and sources.path(value_position["file"])
                == sources.path(label_position["file"])
            ):
                if (value_position.get("sheet"), value_position["row"]) != (
                    label_position.get("sheet"),
                    label_position["row"],
                ):
                    raise ValueError(
                        "A displayed condition and its value come from different original table rows"
                    )
            if str(source_label) != r["label"]:
                raise ValueError("Displayed condition disagrees with its original row")
    sources.refs("comparable-quantity", ap["definition"])
    request = p["question"]
    method = p["method"]
    limit = p["boundary"]
    for key, item in (("question", request), ("method", method), ("boundary", limit)):
        sources.refs(key, item["source"])
    delta = nums[1] - nums[0]
    rel = 100 * delta / abs(nums[0]) if nums[0] else None
    N = int(ap.get("display_digits", 2))
    if not 0 <= N <= 5:
        raise ValueError("Choose a readable measurement precision")
    shown = [printable(v, N) for v in nums]
    if nums[0] != nums[1] and shown[0] == shown[1]:
        raise ValueError("Increase displayed precision to preserve the contrast")
    if delta and round(delta, N) == 0:
        raise ValueError(
            "Increase displayed precision to retain the nonzero difference"
        )
    difference = printable(delta, N)
    if delta > 0:
        difference = "+" + difference
    unit = ap["unit"]
    H = 633
    root = start(p, H)
    for i, (key, item, y) in enumerate(
        (("question", request, 128), ("method", method, 332))
    ):
        g = group(root, key)
        box(g, 48, y, 240, 184, PALE[i], None, r=8)
        label(g, 64, y + 32, item["heading"], 17, 205, TEAL, 700, rows=1)
        label(g, 64, y + 68, item["text"], 18, 207, INK, rows=5)
    plot = group(root, "contrast")
    x0, x1 = 328, 936
    box(plot, x0, 128, x1 - x0, 390, PALE[0], None, r=8)
    label(plot, x0 + 25, 161, ap["name"], 19, x1 - x0 - 45, INK, 700, rows=1)
    a, b, t = chart_axis(min(map(float, nums)), max(map(float, nums)), 4)
    X = lambda v: 450 + (float(v) - a) / (b - a) * 405
    for val in t:
        xx = X(val)
        path(plot, [(xx, 251), (xx, 379)], GRID, 1)
        label(plot, xx, 397, f"{val:g}", 14, 68, MUTE, align="middle", rows=1)
    for i, (r, v, display) in enumerate(zip(rows, nums, shown)):
        y = 281 + i * 60
        c = (BLUE, TEAL)[i]
        label(plot, 345, y + 5, r["label"], 16, 100, INK, 700, rows=2)
        g = group(plot, "compared-" + str(i + 1))
        x = X(v)
        ellipse(g, x, y, 7.5, 7.5, PAPER if i == 0 else c, c, 2.5)
        label(g, x, y - 17, display, 18, 94, c, 700, "middle", 1)
    label(plot, 630, 426, ap["axis_label"], 16, 400, MUTE, align="middle", rows=1)
    label(plot, x0 + 28, 481, difference + " " + unit, 32, 270, TEAL, 700, rows=1)
    label(plot, x0 + 286, 469, ap["difference_caption"], 16, 288, INK, 700, rows=2)
    if ap.get("show_relative") and rel is not None:
        label(plot, x0 + 286, 494, printable(rel, N) + "%", 15, 280, MUTE, rows=1)
    label(group(root, "boundary"), 48, 558, limit["text"], 17, 903, INK, rows=2)
    finish(root, p, H, out)
    return {
        "values": [
            {"label": r["label"], "source": r["source"], "exact": str(v), "shown": x}
            for r, v, x in zip(rows, nums, shown)
        ],
        "unit": unit,
        "absolute_change": str(delta),
        "relative_to_baseline_pct": str(rel)
        if rel is not None and ap.get("show_relative")
        else None,
        "axis": [a, b],
        "claim_limit": limit["text"],
    }
