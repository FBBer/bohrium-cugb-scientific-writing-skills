"""Draw a process with recorded decision gates and explicit rework paths."""

from graphlib import TopologicalSorter, CycleError
from drawing import *
from originals import numeric


def connect(g0, box1, box2, options, color, pattern):
    def end(box, side):
        x, y, w, h = box
        return {
            "left": (x, y + h / 2),
            "right": (x + w, y + h / 2),
            "top": (x + w / 2, y),
            "bottom": (x + w / 2, y + h),
        }[side]

    s, t = options.get(
        "ports",
        ("right", "left")
        if box2[0] > box1[0]
        else ("bottom", "top")
        if box2[1] > box1[1]
        else ("left", "right"),
    )
    via = [tuple(map(numeric, q)) for q in options.get("via", [])]
    if any(not (45 <= x <= 954 and 127 <= y <= 526) for x, y in via):
        raise ValueError("A branch exceeds the workflow panel")
    project = [end(box1, s), *via, end(box2, t)]
    return arrow(
        g0,
        project,
        color,
        2.2,
        mark="arrow" if pattern is None else "open",
        dash=pattern,
    )


def build(p, src, out):
    graph = src.at("protocol", p["source"])
    nodes = {s["id"]: s for s in graph["steps"]}
    boxes = p["view"]
    if set(boxes) != set(nodes) or len(nodes) != len(graph["steps"]):
        raise ValueError("Use every named task step and gate exactly once")
    relations = graph["links"]
    before = {k: [] for k in nodes}
    seen = set()
    for edge in relations:
        key = edge["id"]
        a, b = edge["from"], edge["to"]
        if (
            key in seen
            or a == b
            or a not in nodes
            or b not in nodes
            or edge["condition"] not in ("forward", "pass", "fail", "rework")
        ):
            raise ValueError("Resolve links and distinct endpoints")
        seen.add(key)
        if edge["condition"] != "rework":
            before[b].append(a)
    try:
        tuple(TopologicalSorter(before).static_order())
    except CycleError as exc:
        raise ValueError("Cyclic forward dependency") from exc
    for s, name in nodes.items():
        branches = [i for i in relations if i["from"] == s]
        if name["kind"] == "gate" and (
            len(branches) != 2
            or {b["condition"] for b in branches} != {"pass", "fail"}
            or len({b["to"] for b in branches}) != 2
        ):
            raise ValueError("A quality gate needs distinct pass and fail paths")
    H = 650
    root = canvas(p, H)
    rect(root, 45, 127, 909, 399, PALE[0], GRID, 1, 8)
    routes = {}
    for r in relations:
        key = r["id"]
        a, b = r["from"], r["to"]
        state = r["condition"]
        col = {"forward": MUTE, "pass": JADE, "fail": EARTH, "rework": PURPLE}[state]
        d = p.get("routes", {}).get(key, {})
        item = g(root, "route-" + key)
        route = connect(
            item,
            boxes[a],
            boxes[b],
            d,
            col,
            None if state in ("pass", "forward") else "6 4",
        )
        if "text_xy" in d and r.get("label"):
            x, y = d["text_xy"]
            word(item, x, y, r["label"], 120, 14, col, 700, "middle", 1)
        routes[key] = {"from": a, "to": b, "condition": state, "vertices": route}
        if r.get("source"):
            src.refs("route-" + key, r["source"])
    for k, (x, y, w, h) in boxes.items():
        if not (52 <= x < x + w <= 947 and 144 <= y < y + h <= 515):
            raise ValueError("A step exceeds the diagram")
        item = g(root, "step-" + k)
        meta = nodes[k]
        typ = meta["kind"]
        if typ == "gate":
            poly(
                item,
                [
                    (x + w / 2, y),
                    (x + w, y + h / 2),
                    (x + w / 2, y + h),
                    (x, y + h / 2),
                ],
                EARTH,
                1.35,
                fill=WHITE,
                closed=True,
            )
        else:
            rect(
                item,
                x,
                y,
                w,
                h,
                WHITE,
                JADE if typ == "result" else MUTE,
                1.5,
                12 if typ == "result" else 4,
            )
        word(
            item,
            x + w / 2,
            y + h / 2 + 5,
            meta["label"],
            w * 0.68 if typ == "gate" else w - 12,
            16,
            INK,
            700,
            "middle",
            2,
        )
        if meta.get("source"):
            src.refs("step-" + k, meta["source"])
    word(root, 48, 568, p["interpretation"], 903, 17, INK, 700, max_rows=2)
    src.refs("acceptance", p["rule_source"])
    save(root, out, p, H)
    return {
        "links": routes,
        "steps": nodes,
        "forward_order": list(TopologicalSorter(before).static_order()),
    }
