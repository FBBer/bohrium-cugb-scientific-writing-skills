"""Translate original acquisition records to a shared-clock experimental timeline."""

from vectorpage import (
    start,
    finish,
    group,
    label,
    box,
    path,
    ellipse,
    add,
    chart_axis,
    TEAL,
    BLUE,
    ORANGE,
    GRID,
    INK,
    MUTE,
    PALE,
    PAPER,
)
from sourceio import number
from graphlib import TopologicalSorter, CycleError


def build(p, sources, out):
    src = p["log"]
    roles = src["fields"]
    sources.refs("clock-definition", p["clock"])
    slots = list(p["roles"])
    if len(set(slots)) != len(slots) or not 1 <= len(slots) <= 7:
        raise ValueError("Choose one to seven named acquisition lanes")
    events = {}
    for nr, r in sources.table(src).items():
        if r[roles["role"]] not in slots or any(
            str(r[k]) != str(v) for k, v in src.get("where", {}).items()
        ):
            continue
        data = {
            k: sources.cell("event-" + str(nr), src, nr, c) for k, c in roles.items()
        }
        for k in ("start", "end"):
            data[k] = number(data[k])
        if data["id"] in events or not data["id"] or data["end"] < data["start"]:
            raise ValueError(
                "A source time interval is reversed or the event ID is ambiguous"
            )
        data["row"] = nr
        events[data["id"]] = data
    if not events:
        raise ValueError("The original log contains no selected events")
    for e in events.values():
        needed = [k.strip() for k in (e.get("after") or "").split("|") if k.strip()]
        if any(k not in events for k in needed):
            raise ValueError("A prerequisite named in the source log is missing")
        if e["id"] in needed or any(events[k]["end"] > e["start"] for k in needed):
            raise ValueError("Start time contradicts an original prerequisite")
        e["requires"] = needed
    try:
        TopologicalSorter({k: v["requires"] for k, v in events.items()}).prepare()
    except CycleError as exc:
        raise ValueError("Experimental prerequisites form a cycle") from exc
    for role in slots:
        lane = sorted(
            (e for e in events.values() if e["role"] == role),
            key=lambda v: (v["start"], v["end"]),
        )
        if any(a["end"] > b["start"] for a, b in zip(lane, lane[1:])):
            raise ValueError(f"Shared experimental lane overlaps: {role}")
    lo, hi, ticks = chart_axis(
        min(e["start"] for e in events.values()),
        max(e["end"] for e in events.values()),
        6,
    )
    pos = lambda v: 219 + (v - lo) / (hi - lo) * 712
    H = 293 + len(slots) * 68
    root = start(p, H)
    y1 = 147 + len(slots) * 68
    for tick in ticks:
        x = pos(tick)
        path(root, [(x, 144), (x, y1)], GRID, 1.15)
        label(root, x, y1 + 26, f"{tick:g}", 14, 74, MUTE, align="middle", rows=1)
    label(root, 570, y1 + 53, p["clock_label"], 16, 486, INK, 700, "middle", 1)
    c = {"action": TEAL, "measurement": BLUE, "gate": ORANGE}
    for i, role in enumerate(slots):
        y = 148 + i * 68
        g = group(root, "lane-" + str(i + 1))
        label(g, 50, y + 31, role, 17, 153, INK, 700, rows=1)
        path(g, [(50, y + 55), (944, y + 55)], GRID, 1)
        for e in events.values():
            if e["role"] != role:
                continue
            a, b = pos(e["start"]), pos(e["end"])
            color = c[e["kind"]]
            g0 = group(g, "event-" + str(e["row"]))
            if e["start"] == e["end"]:
                if e["kind"] != "gate":
                    raise ValueError(
                        "Instantaneous marks require an original checkpoint type"
                    )
                add(
                    g0,
                    "polygon",
                    points=f"{a},{y + 11} {a + 6},{y + 17} {a},{y + 23} {a - 6},{y + 17}",
                    fill=color,
                )
            else:
                box(g0, a, y + 11, max(b - a, 1), 16, color, r=3)
            label_x = a if a < 796 else 913
            align = "start" if a < 796 else "end"
            label(
                g0,
                label_x,
                y + 47,
                e["label"],
                13,
                min(166, 938 - label_x) if align == "start" else 168,
                INK,
                align=align,
                rows=1,
            )
    for i, (kind, caption) in enumerate(p["legend"].items()):
        xx = 48 + 302 * i
        if kind not in {e["kind"] for e in events.values()}:
            continue
        if kind == "gate":
            cy = H - 69
            cx = xx + 8
            add(
                root,
                "polygon",
                points=f"{cx},{cy - 6} {cx + 6},{cy} {cx},{cy + 6} {cx - 6},{cy}",
                fill=c[kind],
            )
        else:
            box(root, xx, H - 73, 19, 10, c[kind], r=2)
        label(root, xx + 30, H - 63, caption, 15, 256, MUTE, rows=1)
    finish(root, p, H, out)
    return {
        "time_axis": [lo, hi],
        "events": events,
        "lanes": slots,
        "duration": max(e["end"] for e in events.values())
        - min(e["start"] for e in events.values()),
    }
