"""Show observed time series and a faithfully typed source uncertainty band."""

from drawing import *
from originals import numeric, text


def build(p, src, out):
    meta = p["data"]
    field = meta["fields"]
    src.refs("units-and-band", p["definitions"])
    series = {}
    skip = set(p.get("missing", [None, "", "NA"]))
    for i, r in src.table(meta).items():
        if any(text(r[k]) != text(v) for k, v in meta.get("where", {}).items()):
            continue
        target = "original-row-" + str(i)
        results = {k: src.cell(target, meta, i, f) for k, f in field.items()}
        name = text(results.get("series", p.get("only_label", "Observed")))
        x = numeric(results["x"])
        if name not in p["series"]:
            continue
        dst = series.setdefault(name, {})
        if x in dst:
            raise ValueError("Duplicate time coordinate in the same series")
        raw = [results.get(z) for z in ("value", "low", "high")]
        val, low, high = [None if v in skip else numeric(v) for v in raw]
        if (
            (low is None) != (high is None)
            or low is not None
            and (val is None or not low <= val <= high)
        ):
            raise ValueError(
                "Reported bounds are incomplete, reversed, or exclude the plotted estimate"
            )
        dst[x] = {
            "row": i,
            "x": x,
            "value": val,
            "low": low,
            "high": high,
            "series": name,
        }
    if set(series) != set(p["series"]) or not 1 <= len(series) <= 4:
        raise ValueError("Use one to four named original series")
    numbers = [q for a in series.values() for q in a.values()]
    original_y = [
        q[k] for q in numbers for k in ("value", "low", "high") if q[k] is not None
    ]
    if not original_y:
        raise ValueError("No numeric source observations")
    ax, bx, xt = scale(min(q["x"] for q in numbers), max(q["x"] for q in numbers))
    ay, by, yt = scale(min(original_y), max(original_y))
    X = lambda v: 141 + (v - ax) / (bx - ax) * 775
    Y = lambda v: 462 - (v - ay) / (by - ay) * 277
    H = 688
    root = canvas(p, H)
    word(root, 105, 153, p["y_label"], 785, 18, INK, 700, max_rows=1)
    for x in xt:
        u = X(x)
        poly(root, [(u, 184), (u, 463)], GRID, 1)
        word(root, u, 487, f"{x:g}", 67, 14, MUTE, align="middle", max_rows=1)
    for y in yt:
        u = Y(y)
        poly(root, [(141, u), (916, u)], GRID, 1)
        word(root, 127, u + 4, f"{y:g}", 82, 15, MUTE, align="end", max_rows=1)
    order = list(p["series"])
    used_marks = []
    for k, name in enumerate(order):
        dark = (JADE, BLUE, EARTH, PURPLE)[k]
        light = ("#DCEDE0", "#DFE8F6", "#F2E5DA", "#EEE4F1")[k]
        dash = (None, "6 4", "2 4", "10 3 2 3")[k]
        samples = [series[name][x] for x in sorted(series[name])]
        g0 = g(root, "series-" + str(k + 1))
        blocks = []
        for n in samples + [{"value": None}]:
            if n["value"] is not None:
                blocks.append(n)
            else:
                if blocks:
                    intervals = []
                    for v in blocks + [{"low": None}]:
                        if v["low"] is not None:
                            intervals.append(v)
                        else:
                            if len(intervals) > 1:
                                a = [(X(w["x"]), Y(w["low"])) for w in intervals]
                                b = [
                                    (X(w["x"]), Y(w["high"]))
                                    for w in reversed(intervals)
                                ]
                                ob = poly(
                                    g0, a + b, light, 0.2, fill=light, closed=True
                                )
                                ob.set("fill-opacity", ".84")
                            elif intervals:
                                single = intervals[0]
                                x = X(single["x"])
                                upper, lower = Y(single["high"]), Y(single["low"])
                                poly(g0, [(x, upper), (x, lower)], dark, 1)
                                poly(g0, [(x - 4, upper), (x + 4, upper)], dark, 1)
                                poly(g0, [(x - 4, lower), (x + 4, lower)], dark, 1)
                            intervals = []
                    if len(blocks) > 1:
                        poly(
                            g0,
                            [(X(v["x"]), Y(v["value"])) for v in blocks],
                            dark,
                            2,
                            dash,
                        )
                blocks = []
        for v in samples:
            if v["value"] is None:
                used_marks.append(v["row"])
                continue
            figure = g(g0, "original-row-" + str(v["row"]))
            if k % 2:
                xx, yy = X(v["x"]), Y(v["value"])
                rect(figure, xx - 3.6, yy - 3.6, 7.2, 7.2, WHITE, dark, 1.45, 1)
            else:
                circle(figure, X(v["x"]), Y(v["value"]), 4.3, dark, WHITE, 0.9)
    word(root, 526, 518, p["x_label"], 558, 17, INK, 700, align="middle", max_rows=1)
    for i, name in enumerate(order):
        xx = 50 + 221 * i
        shade = (JADE, BLUE, EARTH, PURPLE)[i]
        poly(
            root,
            [(xx, 565), (xx + 44, 565)],
            shade,
            2,
            (None, "6 4", "2 4", "10 3 2 3")[i],
        )
        if i % 2:
            rect(root, xx + 18, 561, 8, 8, WHITE, shade, 1.5, 1)
        else:
            circle(root, xx + 22, 565, 4, shade, WHITE)
        word(root, xx + 52, 571, name, 155, 16, INK, 700, max_rows=1)
    explanation = (
        p["interval_label"]
        if any(q["low"] is not None for q in numbers)
        else p.get("point_label", "输入为原始读数。")
    )
    word(root, 49, 610, explanation, 890, 15, MUTE, max_rows=1)
    save(root, out, p, H)
    return {
        "rows": numbers,
        "axis": {"x": [ax, bx], "y": [ay, by]},
        "excluded_value_rows": used_marks,
        "interval_meaning": explanation,
    }
