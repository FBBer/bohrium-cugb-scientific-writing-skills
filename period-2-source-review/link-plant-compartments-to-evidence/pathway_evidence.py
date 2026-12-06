"""Draw correctly signed biological steps and a side panel that exposes the source basis."""

from drawing import *
from originals import numeric, text

EFFECT = {
    "stimulates": (JADE, "arrow"),
    "inhibits": (EARTH, "endbar"),
    "moves": (BLUE, "open"),
    "associates": (PURPLE, "none"),
    "binds": (PURPLE, "circle"),
}


def endpoint(bounds, side):
    x, y, w, h = bounds
    return {
        "W": (x, y + h / 2),
        "E": (x + w, y + h / 2),
        "N": (x + w / 2, y),
        "S": (x + w / 2, y + h),
    }[side]


def build(p, src, out):
    data = src.at("biological-record", p["record"])
    nodes = {a["id"]: a for a in data["entities"]}
    zones = list(data["zones"])
    if len(nodes) != len(data["entities"]) or not 1 <= len(zones) <= 4:
        raise ValueError("Review biological identities and named compartments")
    edges = data["relations"]
    if len({i["id"] for i in edges}) != len(edges):
        raise ValueError("Every relationship needs its own original key")
    obs = p["source_cards"]
    if not 1 <= len(obs) <= 5:
        raise ValueError("Show one to five relevant observations in each panel")
    H = max(610, 251 + 124 * len(zones), 227 + 83 * len(obs))
    root = canvas(p, H)
    pos = {}
    regions = {}
    for j, z in enumerate(zones):
        ident = z["id"]
        if ident in regions:
            raise ValueError("Duplicate compartment ID")
        y = 121 + 124 * j
        regions[ident] = (j, y)
        band = g(root, "zone-" + ident)
        rect(band, 44, y, 595, 111, PALE[j], GRID, 1, 8)
        word(band, 57, y + 21, z["label"], 328, 15, MUTE, 700, max_rows=1)
        used = set()
        for k, item in nodes.items():
            if item["zone"] != ident:
                continue
            slot = item["column"]
            if type(slot) is not int or not 0 <= slot < 4 or slot in used:
                raise ValueError(
                    "Supply distinct layout positions within the correct compartment"
                )
            used.add(slot)
            pos[k] = (62 + 143 * slot, y + 45, 118, 46)
    if set(pos) != set(nodes):
        raise ValueError("Some original entities have no compartment")
    links = {}
    for r in edges:
        ident = r["id"]
        start, end = r["from"], r["to"]
        confidence = r["basis"]
        if (
            start not in nodes
            or end not in nodes
            or confidence not in ("direct", "derived", "hypothesis")
            or r["effect"] not in EFFECT
        ):
            raise ValueError("Resolve the original edge and scientific evidence type")
        if start == end:
            raise ValueError("Specify feedback using distinct original endpoints")
        if r.get("crosses") and nodes[start]["zone"] == nodes[end]["zone"]:
            raise ValueError("The declared crossing fails to reach another compartment")
        if r.get("source"):
            src.refs(ident, r["source"])
        a, b = pos[start], pos[end]
        custom = p.get("layout", {}).get(ident, {})
        side = custom.get(
            "ports",
            ["E", "W"]
            if a[1] == b[1] and a[0] <= b[0]
            else ["W", "E"]
            if a[1] == b[1]
            else ["S", "N"]
            if a[1] < b[1]
            else ["N", "S"],
        )
        A, B = endpoint(a, side[0]), endpoint(b, side[1])
        via = [tuple(map(numeric, q)) for q in custom.get("via", [])]
        if not via and a[1] != b[1] and A[0] != B[0]:
            y = (A[1] + B[1]) / 2
            via = [(A[0], y), (B[0], y)]
        if any(not (44 <= x <= 640 and 115 <= y <= H - 110) for x, y in via):
            raise ValueError("Relationship route exceeds the biological panel")
        color, marker = EFFECT[r["effect"]]
        pattern = {"direct": None, "derived": "6 4", "hypothesis": "2 5"}[confidence]
        route = arrow(
            g(root, "edge-" + ident),
            [A, *via, B],
            color,
            2.2,
            mark=marker,
            dash=pattern,
        )
        links[ident] = {
            "from": start,
            "to": end,
            "effect": r["effect"],
            "basis": confidence,
            "marker": marker,
            "compartments": [nodes[start]["zone"], nodes[end]["zone"]],
            "segments": route,
        }
    for key, n in nodes.items():
        if n.get("source"):
            src.refs(key, n["source"])
        x, y, w, h = pos[key]
        typ = n["kind"]
        color = {
            "protein": JADE,
            "process": MUTE,
            "metabolite": EARTH,
            "gene": BLUE,
            "environment": PURPLE,
        }[typ]
        q = g(root, "node-" + key)
        if typ == "metabolite":
            tag(
                q,
                "ellipse",
                cx=x + w / 2,
                cy=y + h / 2,
                rx=w / 2,
                ry=h / 2,
                stroke=color,
                stroke_width=1.6,
                fill=WHITE,
            )
        else:
            rect(q, x, y, w, h, WHITE, color, 1.45, 13 if typ == "process" else 4)
        word(q, x + w / 2, y + 28, n["label"], w - 13, 15, INK, 700, "middle", 2)
    word(root, 673, 130, p["side_heading"], 279, 19, INK, 700, max_rows=1)
    notes = []
    for j, card in enumerate(obs):
        ref = src.refs("claim-" + str(j + 1), card["source"])
        for value in ref:
            if (
                isinstance(value, dict)
                and "claim" in value
                and text(value["claim"]) != text(card["claim"])
            ):
                raise ValueError("Observation differs from the original")
        y = 154 + 83 * j
        q = g(root, "claim-" + str(j + 1))
        background = PALE[j % len(PALE)]
        rect(q, 672, y, 281, 69, background, None, rounding=5)
        word(q, 685, y + 22, card["heading"], 260, 15, JADE, 700, max_rows=1)
        word(q, 685, y + 45, card["claim"], 258, 15, INK, max_rows=2)
        notes.append(card["claim"])
    visible = list(dict.fromkeys(n["effect"] for n in links.values()))
    for i, key in enumerate(visible):
        x = 45 + 183 * i
        if i >= 5:
            raise ValueError("Split relationship legends across multiple figures")
        c, m = EFFECT[key]
        arrow(root, [(x, H - 102), (x + 31, H - 102)], c, 2, mark=m)
        word(root, x + 43, H - 97, p["legend"][key], 138, 14, MUTE, max_rows=1)
    word(root, 47, H - 66, p["evidence_note"], 903, 14, MUTE, max_rows=1)
    save(root, out, p, H)
    return {
        "entities": {
            i: {"zone": n["zone"], "type": n["kind"]} for i, n in nodes.items()
        },
        "relationships": links,
        "observations": notes,
    }
