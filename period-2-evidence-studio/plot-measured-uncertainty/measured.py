"""Read original numeric cells and plot measurements, asymmetric limits and series without silent filtering."""

import math
from drawing import *
from casework import table_rows


def values(root, data, ev, fields, id_prefix="observation-"):
    f = original(root, data["file"])
    rows = table_rows(f, data.get("sheet"))
    h = int(data.get("header", 1))
    head = rows[h - 1]
    out = []
    if "rows" in data:
        subset = data["rows"]
        if (
            not isinstance(subset, list)
            or len(subset) != len(set(subset))
            or any(
                type(i) != int
                or i <= h
                or i > len(rows)
                or all(v in (None, "") for v in rows[i - 1])
                for i in subset
            )
        ):
            raise ValueError("Selected original rows are duplicated, empty or absent")
    for k in fields:
        if data.get(k) and head.count(data[k]) != 1:
            raise ValueError("Missing or ambiguous column " + data[k])
    for n, row in enumerate(rows[h:], h + 1):
        if all(x in (None, "") for x in row):
            continue
        if "rows" in data and n not in data["rows"]:
            continue
        v = {"source_row": n}
        for k in fields:
            if data.get(k):
                ref = {
                    "file": data["file"],
                    "header": h,
                    "row": n,
                    "column": data[k],
                    "allow_empty": True,
                }
                if data.get("sheet"):
                    ref["sheet"] = data["sheet"]
                raw = ev.bind(id_prefix + str(n), ref, k)
                v[k] = (
                    None
                    if raw is None
                    or str(raw).strip().lower() in ("", "na", "nan", "n/a")
                    else raw
                )
        out.append(v)
    return out


def num(v):
    n = float(v)
    if not math.isfinite(n):
        raise ValueError("Infinite measurement")
    return n


def ticks(low, high):
    raw = (high - low) / 5
    e = 10 ** math.floor(math.log10(raw))
    s = next(v * e for v in (1, 2, 2.5, 5, 10) if v * e >= raw)
    start = math.ceil(low / s) * s
    return [start + s * i for i in range(12) if start + s * i <= high + 1.0e-10 * s]


def build(root, out, p, ev):
    d = p["data"]
    rows = values(root, d, ev, ["x", "y", "lo", "hi", "group"])
    valid = []
    missing = []
    log = p.get("y_scale", "linear") == "log10"
    if p.get("y_scale", "linear") not in ("linear", "log10"):
        raise ValueError("Choose a known axis transformation")
    if bool(d.get("lo")) != bool(d.get("hi")):
        raise ValueError("One uncertainty bound is missing")
    for r in rows:
        if any(r.get(k) is None for k in ("x", "y")):
            missing.append(r["source_row"])
            continue
        for k in ("x", "y", "lo", "hi"):
            if k in r and r[k] is not None:
                r[k] = num(r[k])
        if d.get("lo") and (
            r["lo"] is None or r["hi"] is None or not r["lo"] <= r["y"] <= r["hi"]
        ):
            raise ValueError(
                "Invalid uncertainty interval in row " + str(r["source_row"])
            )
        if log and min(r.get("lo", r["y"]), r["y"]) <= 0:
            raise ValueError("Log scale cannot show a zero or negative measurement")
        valid.append(r)
    if not valid:
        raise ValueError("No measurements")
    f = (lambda v: math.log10(v)) if log else (lambda v: v)

    def domain(v, fixed):
        a, b = (min(v), max(v)) if fixed is None else fixed
        if fixed is None and a != b:
            a, b = a - (b - a) * 0.05, b + (b - a) * 0.05
        if a == b:
            a -= 0.5
            b += 0.5
        if a > b or min(v) < a - 1e-8 or max(v) > b + 1e-8:
            raise ValueError("An axis clips actual values")
        return a, b

    lo, hi = domain([r["x"] for r in valid], p.get("x_range"))
    yl, yh = domain(
        [f(r.get(k, r["y"])) for r in valid for k in ("lo", "hi")],
        list(map(f, p["y_range"])) if p.get("y_range") else None,
    )
    X = lambda v: 110 + (v - lo) / (hi - lo) * 640
    Y = lambda v: 416 - (f(v) - yl) / (yh - yl) * 281
    z = frame(p["title"], p.get("subtitle", ""), 575)
    g = el(z, "g", id="axes")
    path(g, [(110, 130), (110, 416), (750, 416)], MUTE, 1)
    yt = p.get(
        "y_ticks",
        [
            10**i
            for i in range(math.ceil(yl), math.floor(yh) + 1)
            if (i - math.ceil(yl)) % max(1, math.ceil((yh - yl) / 6)) == 0
        ]
        if log
        else ticks(yl, yh),
    )
    for v in yt:
        if (
            not math.isfinite(float(v))
            or (log and v <= 0)
            or not yl - 1e-10 <= f(v) <= yh + 1e-10
        ):
            raise ValueError("A y tick lies outside its axis")
        y = Y(v)
        path(g, [(110, y), (750, y)], "#dbe6e2", 1)
        text(g, 95, y + 6, f"{v:g}", 16, MUTE, anchor="end")
    for v in p.get("x_ticks", ticks(lo, hi)):
        if not math.isfinite(float(v)) or not lo - 1e-10 <= v <= hi + 1e-10:
            raise ValueError("An x tick lies outside its axis")
        x = X(v)
        path(g, [(x, 416), (x, 423)], MUTE, 1)
        text(g, x, 444, f"{v:g}", 16, MUTE, anchor="middle")
    text(g, 432, 479, p.get("x_title", d["x"]), 19, INK, anchor="middle")
    text(g, 111, 120, p.get("y_title", d["y"]), 17, MUTE)
    palette = [TEAL, ORANGE, BLUE, "#806b91", "#746438"]
    groups = list(
        dict.fromkeys(
            str(r.get("group") or p.get("series", "Measurement")) for r in valid
        )
    )
    for i, name in enumerate(groups):
        col = palette[i % len(palette)]
        group = el(z, "g", id=f"series-{i + 1}")
        records = [
            r
            for r in valid
            if str(r.get("group") or p.get("series", "Measurement")) == name
        ]
        if p.get("connect"):
            seg = []
            for rr in rows:
                if str(rr.get("group") or p.get("series", "Measurement")) != name:
                    continue
                if rr in records:
                    seg.append((X(rr["x"]), Y(rr["y"])))
                else:
                    if len(seg) > 1:
                        path(group, seg, col, 1.9)
                    seg = []
            if len(seg) > 1:
                path(group, seg, col, 1.9)
        for r in records:
            x, y = X(r["x"]), Y(r["y"])
            v = el(group, "g", id=f"observation-{r['source_row']}")
            if "lo" in r:
                a, b = Y(r["lo"]), Y(r["hi"])
                path(v, [(x, a), (x, b)], col, 1.5)
                for t in (a, b):
                    path(v, [(x - 4, t), (x + 4, t)], col, 1.5)
            circ(v, x, y, 4.7, col, "#fff", 1)
        y = 168 + i * 45
        circ(z, 785, y - 5, 5, col)
        text(z, 800, y, name, 18, INK, True, maxw=172)
    if missing:
        text(
            z,
            785,
            388,
            p.get("missing_note", "Missing x/y") + f" · {len(missing)}",
            16,
            MUTE,
            maxw=165,
        )
    foot(z, p.get("caption", ""), 575)
    save(z, out)
    return {
        "measurements": valid,
        "missing_source_rows": missing,
        "axis": {
            "x": [lo, hi],
            "y_transformed": [yl, yh],
            "y_scale": "log10" if log else "linear",
        },
    }
