"""Create an editable signed heatmap from long-form originals, retaining zero and unavailable cells."""

from vectorpage import (
    start,
    finish,
    label,
    group,
    box,
    path,
    add,
    chart_axis,
    PALE,
    TEAL,
    INK,
    MUTE,
    GRID,
    ORANGE,
    PAPER,
)
from sourceio import norm, number
from decimal import Decimal


def color(value):
    col1 = (232, 241, 233)
    col2 = (29, 112, 96) if value >= 0 else (160, 77, 49)
    f = min(abs(value), 1.0)
    return "#" + "".join(
        f"{round((1 - f) * a + f * b):02x}" for a, b in zip(col1, col2)
    )


def build(p, sources, out):
    d = p["table"]
    fields = d["fields"]
    miss = {norm(x) for x in d.get("missing", [None, "NA", "", "NaN"])}
    all_rows = set()
    all_cols = set()
    vals = {}
    sources.refs("units-and-scale", p["source_units"])
    for i, row in sources.table(d).items():
        if any(norm(row[k]) != norm(v) for k, v in d.get("where", {}).items()):
            continue
        r, c = (norm(row[fields[k]]) for k in ("row", "column"))
        if not r or not c or (r, c) in vals:
            raise ValueError("Matrix coordinate is empty or duplicated")
        all_rows.add(r)
        all_cols.add(c)
        raw = sources.cell(f"cell-{i}", d, i, fields["value"])
        sources.cell(f"cell-{i}", d, i, fields["row"])
        sources.cell(f"cell-{i}", d, i, fields["column"])
        vals[r, c] = (None if norm(raw) in miss else number(raw), i)
    rs = p["rows"]
    cs = p["columns"]
    if (
        len(rs) != len(set(rs))
        or len(cs) != len(set(cs))
        or not (1 <= len(rs) <= 16 and 1 <= len(cs) <= 9)
        or not all_rows <= set(rs)
        or not all_cols <= set(cs)
    ):
        raise ValueError("Review named matrix rows and columns before drawing")
    if p.get("complete") and len(vals) != len(rs) * len(cs):
        raise ValueError("Missing required coordinate in the original matrix")
    nums = [abs(q[0]) for q in vals.values() if q[0] is not None]
    scale = number(p["abs_scale"]) if "abs_scale" in p else max(nums, default=1) or 1
    if scale <= 0 or any(q > scale for q in nums):
        raise ValueError(
            "Use a zero-centred scale that includes every displayed measurement"
        )
    H = max(365, 275 + 53 * len(rs))
    root = start(p, H)
    left = 239
    w = min((950 - left) / len(cs), 207)
    if p.get("axis_name"):
        label(root, left, 122, p["axis_name"], 16, 700, MUTE, 700, rows=1)
    for j, c in enumerate(cs):
        label(root, left + w * (j + 0.5), 155, c, 15, w - 10, INK, 700, "middle", 1)
    cells = []
    g = group(root, "aligned-matrix")
    for k, r in enumerate(rs):
        y = 175 + k * 53
        label(root, 48, y + 30, r, 16, 176, INK, 700, rows=1)
        for j, c in enumerate(cs):
            xx = left + j * w
            v, idx = vals.get((r, c), (None, None))
            ident = "cell-" + str(idx) if idx is not None else f"absent-{k + 1}-{j + 1}"
            cell = group(g, ident)
            f = PAPER if v is None else color(v / scale)
            box(cell, xx, y, w - 4, 49, f, GRID, 1.3, 4)
            if v is None:
                path(cell, [(xx + 11, y + 35), (xx + 25, y + 14)], GRID, 1.8)
                label(
                    cell,
                    xx + (w - 4) * 0.59,
                    y + 29,
                    p.get("missing_label", "NA"),
                    14,
                    w - 36,
                    MUTE,
                    align="middle",
                    rows=1,
                )
            else:
                text = (
                    f"{v:.{p.get('decimals', 3)}f}".rstrip("0").rstrip(".")
                    if p.get("decimals", 3) > 0
                    else f"{v:.0f}"
                )
                text = "0" if v == 0 else f"{v:.4g}" if float(text) == 0 else text
                label(
                    cell,
                    xx + (w - 4) / 2,
                    y + 31,
                    text,
                    17,
                    w - 14,
                    INK if abs(v) / scale < 0.61 else "#FFFFFF",
                    700,
                    "middle",
                    1,
                )
            cells.append(
                {
                    "id": ident,
                    "row_label": r,
                    "column_label": c,
                    "data_row": idx,
                    "value": v,
                    "state": "absent"
                    if idx is None
                    else "missing"
                    if v is None
                    else "observed",
                }
            )
    y = H - 91
    g = group(root, "color-scale")
    for i in range(64):
        box(g, 238 + i * 5, y, 5.1, 17, color((i - 31.5) / 31.5))
    for x, mark in ((238, -scale), (398, 0), (558, scale)):
        label(g, x, y + 36, f"{mark:g}", 14, 70, MUTE, align="middle", rows=1)
    label(g, 591, y + 14, p["legend_unit"], 15, 354, MUTE, rows=1)
    finish(root, p, H, out)
    return {
        "scale": [-scale, 0, scale],
        "cells": cells,
        "observed_zero": sum(x["value"] == 0 for x in cells),
        "explicit_missing": sum(x["state"] == "missing" for x in cells),
        "absent": sum(x["state"] == "absent" for x in cells),
    }
