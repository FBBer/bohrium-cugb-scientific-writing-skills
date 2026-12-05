"""Compare source-supported biological observations under aligned perturbations."""

from vectorpage import (
    start,
    finish,
    label,
    box,
    ellipse,
    group,
    path,
    PALE,
    TEAL,
    BLUE,
    ORANGE,
    INK,
    MUTE,
    GRID,
    PAPER,
)


def build(p, source, out):
    d = p["observations"]
    cols = d["fields"]
    branch = list(p["compared_conditions"])
    order = list(p["checks"])
    if (
        len(set(branch)) != len(branch)
        or not 2 <= len(branch) <= 3
        or len(set(order)) != len(order)
        or not 1 <= len(order) <= 6
    ):
        raise ValueError(
            "Choose two or three actual conditions and up to six distinct observations"
        )
    facts = {}
    for i, row in source.table(d).items():
        cond, row_key = (row[cols[k]] for k in ("condition", "checkpoint"))
        if cond not in branch or row_key not in order:
            continue
        key = (cond, row_key)
        if key in facts:
            raise ValueError(
                "Multiple original records at a checkpoint. Resolve sample or stage before plotting"
            )
        observed = source.cell("observation-" + str(i), d, i, cols["observed"])
        qualification = source.cell("observation-" + str(i), d, i, cols["level"])
        source.cell("observation-" + str(i), d, i, cols["condition"])
        source.cell("observation-" + str(i), d, i, cols["checkpoint"])
        if not observed or qualification not in p["legend"]:
            raise ValueError(
                "A result requires a reported state and known evidence level"
            )
        if "support" in d:
            text = source.cell("observation-" + str(i), d, i, d["support"])
            source.refs("observation-" + str(i), p["support_locators"][text])
        facts[key] = {
            "record": i,
            "checkpoint": row_key,
            "condition": cond,
            "value": observed,
            "level": qualification,
        }
    if not all(any(k[0] == c for k in facts) for c in branch):
        raise ValueError("A named condition is absent in the original material")
    H = 329 + 76 * len(order)
    root = start(p, H)
    left = 244
    w = (954 - left) / len(branch)
    for i, name in enumerate(branch):
        x = left + i * w
        box(root, x + 3, 131, w - 12, 39, PALE[i], None, r=5)
        label(root, x + w / 2, 156, name, 17, w - 19, INK, 700, "middle", 1)
    marks = {
        "measured": TEAL,
        "described": BLUE,
        "interpreted": ORANGE,
        "unmeasured": MUTE,
    }
    visible = []
    for j, key in enumerate(order):
        y = 190 + j * 76
        g = group(root, "comparison-" + str(j + 1))
        path(g, [(48, y - 1), (952, y - 1)], GRID, 1)
        label(g, 49, y + 25, key, 17, 175, INK, 700, rows=2)
        for i, cond in enumerate(branch):
            begin = left + i * w
            f = facts.get((cond, key))
            if not f:
                label(
                    g,
                    begin + 25,
                    y + 29,
                    p.get("absence", "未给出"),
                    15,
                    w - 48,
                    MUTE,
                    rows=2,
                )
                continue
            style = marks[f["level"]]
            node = group(g, "observation-" + str(f["record"]))
            if f["level"] in ("interpreted", "unmeasured"):
                ellipse(node, begin + 11, y + 21, 4, 4, PAPER, style, 1.7)
            else:
                ellipse(node, begin + 11, y + 21, 4, 4, style)
            label(node, begin + 24, y + 28, f["value"], 16, w - 40, INK, rows=3)
            visible.append(f)
    y = 207 + 76 * len(order)
    for j, k in enumerate(dict.fromkeys(r["level"] for r in visible)):
        x = 49 + 226 * j
        st = marks[k]
        ellipse(
            root,
            x + 4,
            y - 5,
            4,
            4,
            PAPER if k in ("interpreted", "unmeasured") else st,
            st,
            1.4,
        )
        label(root, x + 15, y, p["legend"][k], 15, 206, MUTE, rows=1)
    lim = p["scope"]
    source.refs("scope", lim["source"])
    label(group(root, "scope"), 49, H - 75, lim["text"], 17, 904, INK, 700, rows=2)
    finish(root, p, H, out)
    return {
        "conditions": branch,
        "observations": visible,
        "explicit_missing_cells": [
            {"condition": c, "checkpoint": k}
            for c in branch
            for k in order
            if (c, k) not in facts
        ],
        "scope": lim["text"],
    }
