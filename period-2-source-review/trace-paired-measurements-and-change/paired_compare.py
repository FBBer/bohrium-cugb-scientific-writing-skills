"""Check matched source observations against identity and signed paired differences."""

from decimal import Decimal
from statistics import median
from drawing import *
from originals import numeric, text


def build(p, source, out):
    cfg = p["data"]
    spec = cfg["fields"]
    levels = p["levels"]
    if len(levels) != 2 or levels[0] == levels[1]:
        raise ValueError(
            "Choose two distinct original conditions in the requested order"
        )
    source.refs("unit-and-condition", p["definition"])
    keys = {}
    ignored = []
    for i, row in source.table(cfg).items():
        stage = text(row[spec["level"]])
        if stage not in levels:
            ignored.append(i)
            continue
        ident = text(source.cell("row-" + str(i), cfg, i, spec["id"]))
        if ident in ("", "None"):
            raise ValueError("Every source measurement has a matching ID")
        source.cell("row-" + str(i), cfg, i, spec["level"])
        val = source.cell("row-" + str(i), cfg, i, spec["value"])
        datum = None if text(val) in ("", "NA", "NaN", "None") else numeric(val)
        item = keys.setdefault(ident, {})
        if stage in item:
            raise ValueError("Duplicate unit and condition in original measurements")
        item[stage] = (datum, i)
    pairs = []
    missing = []
    for ident, records in keys.items():
        a, ra = records.get(levels[0], (None, None))
        b, rb = records.get(levels[1], (None, None))
        if a is None or b is None:
            missing.append({"id": ident, "a": a, "b": b, "rows": [ra, rb]})
        else:
            signed = float(Decimal(str(b)) - Decimal(str(a)))
            pairs.append(
                {"id": ident, "a": a, "b": b, "delta": signed, "rows": [ra, rb]}
            )
    if not 1 <= len(pairs) <= 18:
        raise ValueError(
            "Use one to eighteen matched objects per figure or split on a defensible factor"
        )
    points = [x[k] for x in pairs for k in ("a", "b")]
    points.extend(r[k] for r in missing for k in ("a", "b") if r[k] is not None)
    lo, hi, ticks = scale(min(points), max(points), 4)
    dl, dh, dt = scale(
        min(0, *[x["delta"] for x in pairs]), max(0, *[x["delta"] for x in pairs]), 4
    )
    H = max(610, (344 if missing else 296) + 32 * len(pairs))
    root = canvas(p, H)
    left, top, size = 109, 175, 330
    X = lambda v: left + (v - lo) / (hi - lo) * size
    Y = lambda v: top + size - (v - lo) / (hi - lo) * size
    D = lambda v: 663 + (v - dl) / (dh - dl) * 267
    lab = p["unit"]
    word(root, 48, 132, p["paired_title"], 400, 20, INK, 700, max_rows=1)
    word(root, 541, 132, p["change_title"], 410, 20, INK, 700, max_rows=1)
    for t in ticks:
        x, y = X(t), Y(t)
        poly(root, [(x, top), (x, top + size)], GRID, 1)
        poly(root, [(left, y), (left + size, y)], GRID, 1)
        word(
            root, x, top + size + 22, f"{t:g}", 72, 14, MUTE, align="middle", max_rows=1
        )
        word(root, left - 9, y + 4, f"{t:g}", 76, 14, MUTE, align="end", max_rows=1)
    poly(g(root, "identity"), [(X(lo), Y(lo)), (X(hi), Y(hi))], MUTE, 1.3, "5 5")
    word(root, 109, 160, levels[1] + f" / {lab}", 313, 15, MUTE, max_rows=1)
    word(
        root,
        277,
        top + size + 49,
        levels[0] + f" / {lab}",
        333,
        15,
        MUTE,
        align="middle",
        max_rows=1,
    )
    data_end = 175 + 32 * len(pairs)
    for t in dt:
        x = D(t)
        poly(
            root,
            [(x, 174), (x, data_end)],
            MUTE if t == 0 else GRID,
            1.4 if t == 0 else 0.9,
        )
        word(root, x, data_end + 22, f"{t:g}", 58, 14, MUTE, align="middle", max_rows=1)
    for i, q in enumerate(sorted(pairs, key=lambda v: (v["delta"], v["id"]))):
        a, b, d, ident = (q[k] for k in ("a", "b", "delta", "id"))
        group = g(root, "pair-" + str(q["rows"][0]))
        tint = JADE if d >= 0 else EARTH
        circle(group, X(a), Y(b), 5.4, tint, WHITE, 0.9)
        word(group, 538, 194 + 32 * i, ident, 116, 15, INK, 700, max_rows=1)
        y = 189 + 32 * i
        poly(group, [(D(0), y), (D(d), y)], tint, 2)
        circle(group, D(d), y, 5, tint, WHITE, 0.8)
    med = median(q["delta"] for q in pairs)
    labels = p.get("labels", {})
    summary = labels.get("summary", "完整配对 {count} · 中位变化 {median:g} {unit}")
    word(
        root,
        542,
        data_end + 53,
        summary.format(count=len(pairs), median=med, unit=lab),
        399,
        16,
        INK,
        700,
        max_rows=2,
    )
    if missing:
        note = labels.get("missing", "保留单端读数 {count} 个对象，差值缺失。").format(
            count=len(missing)
        )
        word(root, 542, data_end + 95, note, 399, 15, MUTE, max_rows=2)
    save(root, out, p, H)
    return {
        "paired": pairs,
        "unmatched": missing,
        "ignored_other_conditions": ignored,
        "n": len(pairs),
        "median_signed_change": med,
        "axis_limits": {"matched": [lo, hi], "delta": [dl, dh]},
    }
