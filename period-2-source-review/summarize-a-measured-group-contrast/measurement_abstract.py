"""Turn a directly sourced intervention or comparison into one supported graphical claim."""

from statistics import median
from drawing import *
from originals import numeric, text


def build(p, src, out):
    d = p["data"]
    fields = d["columns"]
    raw = {c: [] for c in p["conditions"]}
    if len(raw) != 2:
        raise ValueError("Select exactly two actual comparison conditions")
    for i, row in src.table(d).items():
        name = row[fields["condition"]]
        if name not in raw:
            continue
        src.cell("result-" + str(i), d, i, fields["condition"])
        value = src.cell("result-" + str(i), d, i, fields["measurement"])
        if value not in p.get("missing", ["", None, "NA"]):
            raw[name].append([i, numeric(value)])
    if any(not a for a in raw.values()):
        raise ValueError("Each comparison needs actual measured values")
    total = [q[1] for group in raw.values() for q in group]
    lo, hi, ticks = scale(min(total), max(total), 5)
    X = lambda v: 655 + (v - lo) / (hi - lo) * 263
    stats = {
        k: {
            "n": len(a),
            "median": median(v for _, v in a),
            "min": min(v for _, v in a),
            "max": max(v for _, v in a),
            "source_rows": [i for i, _ in a],
        }
        for k, a in raw.items()
    }
    one, two = [q["median"] for q in stats.values()]
    change = two - one
    digits = int(p.get("digits", 2))
    if not 0 <= digits <= 6 or change and round(change, digits) == 0:
        raise ValueError("Use enough digits to represent the true median contrast")
    signed = f"{change:+.{digits}f}" if change else "0"
    featured = (
        p["feature"]["text"].replace("{change}", signed).replace("{unit}", p["unit"])
    )
    src.refs("study-aim", p["study"]["source"])
    src.refs("scope", p["scope"]["source"])
    src.refs("representative-result", p["feature"]["source"])
    step = p["process"]
    if not 2 <= len(step) <= 3:
        raise ValueError("Summarize the tested process in two or three sourced actions")
    root = canvas(p, 657)
    word(root, 49, 132, p["study"]["text"], 897, 20, INK, 700, max_rows=1)
    area = g(root, "process")
    for j, info in enumerate(step):
        y = 190 + j * (260 / (len(step) - 0.5))
        src.refs(f"method-{j + 1}", info["source"])
        rect(area, 46, y, 365, 69, PALE[j], None, rounding=7)
        word(area, 61, y + 26, info["name"], 339, 17, INK, 700, max_rows=1)
        word(area, 61, y + 52, info["description"], 338, 15, MUTE, max_rows=1)
        if j < len(step) - 1:
            arrow(
                area,
                [(228, y + 75), (228, y + 260 / (len(step) - 0.5) - 7)],
                JADE,
                1.5,
                mark="open",
            )
    g0 = g(root, "measured-results")
    rect(g0, 446, 187, 506, 328, PALE[0], None, rounding=7)
    word(g0, 467, 221, p["result_heading"], 465, 18, INK, 700, max_rows=1)
    word(g0, 467, 249, p["axis_label"], 466, 15, MUTE, max_rows=1)
    for j, condition in enumerate(raw):
        y = 295 + j * 75
        col = (BLUE, JADE)[j]
        item = g(g0, "condition-" + str(j + 1))
        s = stats[condition]
        word(item, 467, y + 2, condition, 171, 16, INK, 700, max_rows=2)
        word(item, 467, y + 26, f"n = {s['n']}", 153, 14, MUTE, max_rows=1)
        a, m, b = (X(s[k]) for k in ("min", "median", "max"))
        poly(item, [(a, y), (b, y)], col, 2.5)
        poly(item, [(a, y - 5), (a, y + 5)], col, 1.5)
        poly(item, [(b, y - 5), (b, y + 5)], col, 1.5)
        for i, (_, v) in enumerate(sorted(raw[condition], key=lambda q: q[1])):
            circle(item, X(v), y + 12 + 7 * (i % 3), 2.7, WHITE, col, 1)
        poly(
            item,
            [(m, y - 7), (m + 7, y), (m, y + 7), (m - 7, y)],
            WHITE,
            1,
            fill=col,
            closed=True,
        )
        word(item, m, y - 18, f"{s['median']:g}", 76, 15, col, 700, "middle", 1)
    for t in ticks:
        x = X(t)
        poly(g0, [(x, 411), (x, 419)], MUTE, 1)
        word(g0, x, 439, f"{t:g}", 69, 14, MUTE, align="middle", max_rows=1)
    poly(g0, [(655, 415), (918, 415)], MUTE, 1)
    word(g0, 467, 479, featured, 466, 19, JADE, 700, max_rows=2)
    word(root, 47, 562, p["scope"]["text"], 907, 16, INK, max_rows=2)
    word(root, 47, 598, p["range_label"], 901, 14, MUTE, max_rows=1)
    save(root, out, p, 657)
    return {
        "group_summaries": stats,
        "difference_of_medians": change,
        "scope": p["scope"]["text"],
        "unit": p["unit"],
    }
