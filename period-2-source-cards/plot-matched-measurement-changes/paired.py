"""Join observations by unit and condition and show raw endpoints together with signed change."""

from decimal import Decimal
from statistics import median
from vector import *
from material import finite


def nice(lo, hi):
    if hi <= lo:
        hi = lo + max(1, abs(lo) * 0.2)
    scale = (hi - lo) / 4
    power = 10 ** math.floor(math.log10(scale))
    step = next(s * power for s in [1, 2, 2.5, 5, 10] if s * power >= scale)
    a = math.floor(lo / step) * step
    b = math.ceil(hi / step) * step
    return a, b, [a + step * i for i in range(round((b - a) / step) + 1)]


def group_rows(p, L):
    ds = p["data"]
    ka, kt, kv = ds["unit_id"], ds["condition"], ds["value"]
    a, b = map(str, p["levels"])
    if a == b:
        raise ValueError("The two conditions must differ")
    data = {}
    excluded = []
    miss = {str(z) for z in ds.get("missing", ["", "NA", "NaN", "None"])}
    for rn, rr in L.table(ds):
        if any(k not in rr for k in [ka, kt, kv]):
            raise ValueError("An original measurement column is missing")
        level = str(rr[kt])
        id = str(rr[ka])
        obj = f"pair-{rn}"
        if level not in (a, b):
            excluded.append(rn)
            continue
        if rr[ka] is None or not id.strip():
            raise ValueError("Blank observational unit")
        for k in (ka, kt, kv):
            L.cell(obj, ds, rn, k)
        rec = data.setdefault(id, {})
        if level in rec:
            raise ValueError(
                "Duplicate unit-condition observation: "
                + id
                + " / "
                + level
                + "; select the replicate level explicitly"
            )
        v = rr[kv]
        rec[level] = (None if v is None or str(v).strip() in miss else finite(v), rn)
    return a, b, data, excluded


def build(root, out, p, L):
    a, b, data, exc = group_rows(p, L)
    if p.get("unit_source"):
        L.refs(
            "measurement-unit",
            p["unit_source"],
            "source definition of time and measurement units",
        )
    if not data:
        raise ValueError("No source rows match the requested conditions")
    if len(data) > 33:
        raise ValueError(
            "Split into named facets or draw the data-specific full panel and finalize"
        )
    row = {}
    for k, v in data.items():
        va, ar = v.get(a, (None, None))
        vb, br = v.get(b, (None, None))
        dif = (
            float(Decimal(str(vb)) - Decimal(str(va)))
            if va is not None and vb is not None
            else None
        )
        row[k] = {"a": va, "b": vb, "delta": dif, "a_row": ar, "b_row": br}
    vals = [v for z in row.values() for v in (z["a"], z["b"]) if v is not None]
    deltas = [z["delta"] for z in row.values() if z["delta"] is not None]
    if not vals:
        raise ValueError("No numeric observations")
    al, ah, xt = nice(min(vals), max(vals))
    dl, dh, dt = nice(min([0] + deltas), max([0] + deltas))
    x = lambda v: 186 + (v - al) / (ah - al) * 346
    y = lambda v: 648 + (v - dl) / (dh - dl) * 266
    keys = list(row)
    if p.get("order") == "delta":
        keys.sort(key=lambda k: (row[k]["delta"] is None, row[k]["delta"] or 0, k))
    H = max(525, 314 + len(keys) * 28)
    top = 183
    bottom = top + 28 * (len(keys) - 1)
    end = bottom + 16
    doc = art(p, H)
    text(
        doc,
        55,
        134,
        p.get("unit_label", p["data"]["unit_id"]),
        17,
        125,
        MUTE,
        True,
        maxlines=1,
    )
    text(doc, 185, 134, p["measure_label"], 19, 355, INK, True, maxlines=1)
    text(doc, 647, 134, p["delta_label"], 19, 292, INK, True, maxlines=1)
    for tx in xt:
        xx = x(tx)
        points(doc, [(xx, 155), (xx, end)], GRID, 1)
        text(doc, xx, end + 26, f"{tx:g}", 15, 70, MUTE, anchor="middle")
    for tx in dt:
        xx = y(tx)
        points(
            doc,
            [(xx, 155), (xx, end)],
            MUTE if abs(tx) < 1e-10 else GRID,
            1.7 if abs(tx) < 1e-10 else 1,
        )
        text(doc, xx, end + 26, f"{tx:g}", 15, 70, MUTE, anchor="middle")
    for i, k in enumerate(keys):
        v = row[k]
        yy = top + 28 * i
        g = group(doc, "unit-" + str(i + 1))
        text(g, 55, yy + 5, k, 16, 117, maxlines=1)
        if v["a"] is not None and v["b"] is not None:
            points(g, [(x(v["a"]), yy), (x(v["b"]), yy)], "#8ca7a6", 2)
            xx = y(v["delta"])
            points(g, [(y(0), yy), (xx, yy)], JADE if v["delta"] >= 0 else OCHRE, 2.6)
            dot(g, xx, yy, 4, JADE if v["delta"] >= 0 else OCHRE)
        for lev, style in [("a", BLUE), ("b", OCHRE)]:
            if v[lev] is not None:
                rr = v[lev + "_row"]
                sub = group(g, "pair-" + str(rr))
                xx = x(v[lev])
                if lev == "a":
                    dot(sub, xx, yy, 5.5, PAPER, style)
                else:
                    points(
                        sub,
                        [(xx, yy - 5), (xx + 5, yy), (xx, yy + 5), (xx - 5, yy)],
                        style,
                        1,
                        style,
                        closed=True,
                    )
        if v["delta"] is None:
            text(g, 650, yy + 5, p.get("no_pair", "Unpaired"), 14, 180, MUTE)
    base = end + 63
    dot(doc, 187, base - 5, 5.5, PAPER, BLUE)
    text(doc, 201, base, a, 16, 140)
    points(
        doc,
        [(368, base - 10), (373, base - 5), (368, base), (363, base - 5)],
        OCHRE,
        1,
        OCHRE,
        closed=True,
    )
    text(doc, 382, base, b, 16, 145)
    text(
        doc,
        647,
        base,
        p.get("n_label", "Complete pairs") + f" = {len(deltas)}",
        16,
        285,
    )
    footer(doc, p, H)
    store_svg(doc, out)
    return {
        "levels": [a, b],
        "units": row,
        "complete_pairs": len(deltas),
        "median_change": median(deltas) if deltas else None,
        "excluded_other_conditions": exc,
        "axis_limits": [[al, ah], [dl, dh]],
    }
