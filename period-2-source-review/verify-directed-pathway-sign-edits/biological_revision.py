"""Reconcile cited pathway signs in the native SVG and compare retained scientific objects."""

from lxml import etree as E
from originals import text
import hashlib

SVG = "http://www.w3.org/2000/svg"


def node(parent, name, **attrs):
    return E.SubElement(
        parent,
        f"{{{SVG}}}{name}",
        {k.replace("_", "-"): str(v) for k, v in attrs.items()},
    )


def stable(e):
    return hashlib.sha256(E.tostring(e, method="c14n")).hexdigest()


def build(p, src, out):
    base = src.file(p["art"])
    tree = E.parse(str(base), E.XMLParser(resolve_entities=False, no_network=True))
    root = tree.getroot()
    if E.QName(root).localname != "svg" or root.xpath("//*[local-name()='script']"):
        raise ValueError("Use original editable pathway artwork")
    all_nodes = root.xpath("//*[@id]")
    IDs = {x.get("id"): x for x in all_nodes}
    if len(all_nodes) != len(IDs):
        raise ValueError("Source pathway IDs cannot be ambiguous")
    actions = p["corrections"]
    by_id = {script["id"]: script for script in actions}
    if not by_id or by_id.keys() - IDs.keys() or len(by_id) != len(actions):
        raise ValueError("Identify exactly each pathway edge that needs a correction")
    changed = set(by_id)
    for k in by_id:
        changed.update(x.get("id") for x in IDs[k].iterancestors())
    protected = {k: stable(x) for k, x in IDs.items() if k not in changed}
    colors = {
        "inhibits": "#A75C36",
        "activates": "#267A64",
        "associates": "#555F60",
        "transports": "#416794",
    }
    defs = E.Element(f"{{{SVG}}}defs")
    root.insert(0, defs)
    recorded = []
    for key, spec in by_id.items():
        subject = IDs[key]
        if E.QName(subject).localname not in ("path", "line", "polyline"):
            raise ValueError("Use a native directed path or line")
        r = src.at(key, spec["new_source"])
        biologic = r["relation"]
        if (
            subject.get("data-from") != r["from"]
            or subject.get("data-to") != r["to"]
            or r["from"] == r["to"]
        ):
            raise ValueError("Evidence names a different source or target")
        old = subject.get("data-relation")
        if old != spec["old_relation"] or biologic not in colors:
            raise ValueError(
                "Confirm the current original relation and requested biology evidence"
            )
        mark_id = "native-sign-" + key
        if mark_id in IDs:
            raise ValueError("The editable sign ID conflicts with an original object")
        c = colors[biologic]
        if biologic != "associates":
            height = 20 if biologic == "inhibits" else 12
            z = node(
                defs,
                "marker",
                id=mark_id,
                viewBox=f"-4 {-height / 2:g} 14 {height}",
                refX=8,
                refY=0,
                markerWidth=14,
                markerHeight=height,
                markerUnits="userSpaceOnUse",
                orient="auto",
                overflow="visible",
            )
            if biologic == "inhibits":
                node(z, "path", d="M5 -9 L5 9", fill="none", stroke=c, stroke_width=2.8)
            elif biologic == "activates":
                node(z, "path", d="M0 -4 L8 0 L0 4 Z", fill=c)
            else:
                node(
                    z,
                    "path",
                    d="M0 -4 L8 0 L0 4",
                    stroke=c,
                    stroke_width=1.8,
                    fill="none",
                )
            subject.set("marker-end", "url(#" + mark_id + ")")
        else:
            subject.attrib.pop("marker-end", None)
        subject.set("stroke", c)
        if biologic == "associates" or r.get("basis") == "hypothesis":
            subject.set("stroke-dasharray", "5 4")
        else:
            subject.attrib.pop("stroke-dasharray", None)
        subject.set("data-relation", biologic)
        recorded.append(
            {
                "id": key,
                "from": r["from"],
                "to": r["to"],
                "original": old,
                "corrected": biologic,
                "basis": r.get("basis"),
                "data": {
                    k: subject.get(k)
                    for k in ("d", "x1", "x2", "y1", "y2", "points")
                    if subject.get(k)
                },
            }
        )
    if set(p.get("retain", [])) - protected.keys() or any(
        stable(IDs[k]) != v for k, v in protected.items()
    ):
        raise ValueError("A retained scientific object changed")
    tree.write(str(out), encoding="UTF-8", xml_declaration=True)
    return {"corrections": recorded, "retained": sorted(protected)}
